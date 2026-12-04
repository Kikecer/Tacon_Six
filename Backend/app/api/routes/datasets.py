
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.dataset import Dataset
from app.models.competition import Competition
from app.models.season import Season
from app.schemas.dataset import (
    DatasetResponse,
    DatasetType,
    HistoricalResultsProcessResponse,
)
from app.services.import_service import ImportService
from app.services.historical_results_service import (
    DatasetProcessingError,
    HistoricalResultsService,
)


router = APIRouter(prefix="/datasets", tags=["Datasets"])

UPLOAD_DIR = Path(__file__).resolve().parents[3] / "uploads"
MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB


@router.post("/upload", response_model=DatasetResponse)
def upload_dataset(
    file: UploadFile = File(...),
    name: str = Form(...),
    dataset_type: DatasetType = Form(...),
    competition_id: int | None = Form(None),
    season_id: int | None = Form(None),
    description: str | None = Form(None),
    db: Session = Depends(get_db)
):
    extension = Path(file.filename or "").suffix.lower()

    if extension not in {".csv", ".xlsx"}:
        raise HTTPException(
            status_code=400,
            detail="Solo se permiten archivos CSV y XLSX."
        )

    if competition_id is not None:
        competition = db.get(Competition, competition_id)

        if competition is None:
            raise HTTPException(
                status_code=404,
                detail="La competición no existe."
            )

    if season_id is not None:
        season = db.get(Season, season_id)

        if season is None:
            raise HTTPException(
                status_code=404,
                detail="La temporada no existe."
            )

        if competition_id is not None and season.competition_id != competition_id:
            raise HTTPException(
                status_code=400,
                detail="La temporada no pertenece a esa competición."
            )

        if competition_id is None:
            competition_id = season.competition_id

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    original_filename = Path(file.filename).name
    stored_filename = f"{uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / stored_filename

    try:
        file_size = 0

        with file_path.open("wb") as destination:
            while chunk := file.file.read(1024 * 1024):
                file_size += len(chunk)

                if file_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="El archivo supera el límite de 25 MB."
                    )

                destination.write(chunk)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="El archivo está vacío."
            )

        df = ImportService.read_file(str(file_path))

        if len(df.columns) == 0:
            raise HTTPException(
                status_code=400,
                detail="El archivo no contiene columnas."
            )

        inspection = ImportService.inspect_dataset(df)

        dataset = Dataset(
            name=name,
            original_filename=original_filename,
            file_path=str(file_path),
            file_format=extension.lstrip("."),
            dataset_type=dataset_type.value,
            competition_id=competition_id,
            season_id=season_id,
            status="uploaded",
            total_rows=inspection["total_rows"],
            valid_rows=inspection["valid_rows"],
            invalid_rows=inspection["invalid_rows"],
            description=description
        )

        db.add(dataset)
        db.commit()
        db.refresh(dataset)

        return dataset

    except HTTPException:
        db.rollback()
        file_path.unlink(missing_ok=True)
        raise

    except Exception as error:
        db.rollback()
        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=422,
            detail=f"No se pudo importar el archivo: {str(error)}"
        )


@router.post(
    "/{dataset_id}/process",
    response_model=HistoricalResultsProcessResponse,
)
def process_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
):
    dataset = db.get(Dataset, dataset_id)

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="El dataset no existe.",
        )

    if dataset.status == "processed":
        raise HTTPException(
            status_code=409,
            detail="Este dataset ya fue procesado.",
        )

    if dataset.dataset_type != DatasetType.HISTORICAL_RESULTS.value:
        raise HTTPException(
            status_code=400,
            detail="Este endpoint solo procesa datasets de resultados históricos.",
        )

    try:
        return HistoricalResultsService.process(db, dataset)
    except DatasetProcessingError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error
