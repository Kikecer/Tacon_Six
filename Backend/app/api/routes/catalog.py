from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.competition import (
    CompetitionCreate,
    CompetitionRead,
    CompetitionUpdate,
)
from app.schemas.season import SeasonCreate, SeasonRead, SeasonUpdate
from app.schemas.team import TeamCreate, TeamRead, TeamUpdate
from app.services.catalog_service import (
    CatalogConflictError,
    CatalogNotFoundError,
    CatalogService,
)


router = APIRouter(tags=["Catalog"])


@router.get(
    "/competitions",
    response_model=list[CompetitionRead],
    tags=["Competitions"],
)
def list_competitions(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return CatalogService.list_competitions(db, limit, offset)


@router.post(
    "/competitions",
    response_model=CompetitionRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Competitions"],
)
def create_competition(
    data: CompetitionCreate,
    db: Session = Depends(get_db),
):
    try:
        return CatalogService.create_competition(db, data)
    except CatalogConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.get(
    "/competitions/{competition_id}",
    response_model=CompetitionRead,
    tags=["Competitions"],
)
def get_competition(
    competition_id: int,
    db: Session = Depends(get_db),
):
    try:
        return CatalogService.get_competition(db, competition_id)
    except CatalogNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.patch(
    "/competitions/{competition_id}",
    response_model=CompetitionRead,
    tags=["Competitions"],
)
def update_competition(
    competition_id: int,
    data: CompetitionUpdate,
    db: Session = Depends(get_db),
):
    try:
        return CatalogService.update_competition(db, competition_id, data)
    except CatalogNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except CatalogConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.delete(
    "/competitions/{competition_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Competitions"],
)
def delete_competition(
    competition_id: int,
    db: Session = Depends(get_db),
):
    try:
        CatalogService.delete_competition(db, competition_id)
    except CatalogNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except CatalogConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/seasons",
    response_model=list[SeasonRead],
    tags=["Seasons"],
)
def list_seasons(
    competition_id: int | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    try:
        return CatalogService.list_seasons(db, limit, offset, competition_id)
    except CatalogNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post(
    "/seasons",
    response_model=SeasonRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Seasons"],
)
def create_season(
    data: SeasonCreate,
    db: Session = Depends(get_db),
):
    try:
        return CatalogService.create_season(db, data)
    except CatalogNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except CatalogConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.get(
    "/seasons/{season_id}",
    response_model=SeasonRead,
    tags=["Seasons"],
)
def get_season(
    season_id: int,
    db: Session = Depends(get_db),
):
    try:
        return CatalogService.get_season(db, season_id)
    except CatalogNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.patch(
    "/seasons/{season_id}",
    response_model=SeasonRead,
    tags=["Seasons"],
)
def update_season(
    season_id: int,
    data: SeasonUpdate,
    db: Session = Depends(get_db),
):
    try:
        return CatalogService.update_season(db, season_id, data)
    except CatalogNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except CatalogConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.delete(
    "/seasons/{season_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Seasons"],
)
def delete_season(
    season_id: int,
    db: Session = Depends(get_db),
):
    try:
        CatalogService.delete_season(db, season_id)
    except CatalogNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except CatalogConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/teams",
    response_model=list[TeamRead],
    tags=["Teams"],
)
def list_teams(
    competition_id: int | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    try:
        return CatalogService.list_teams(db, limit, offset, competition_id)
    except CatalogNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post(
    "/teams",
    response_model=TeamRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Teams"],
)
def create_team(
    data: TeamCreate,
    db: Session = Depends(get_db),
):
    try:
        return CatalogService.create_team(db, data)
    except CatalogNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except CatalogConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.get(
    "/teams/{team_id}",
    response_model=TeamRead,
    tags=["Teams"],
)
def get_team(
    team_id: int,
    db: Session = Depends(get_db),
):
    try:
        return CatalogService.get_team(db, team_id)
    except CatalogNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.patch(
    "/teams/{team_id}",
    response_model=TeamRead,
    tags=["Teams"],
)
def update_team(
    team_id: int,
    data: TeamUpdate,
    db: Session = Depends(get_db),
):
    try:
        return CatalogService.update_team(db, team_id, data)
    except CatalogNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except CatalogConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.delete(
    "/teams/{team_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Teams"],
)
def delete_team(
    team_id: int,
    db: Session = Depends(get_db),
):
    try:
        CatalogService.delete_team(db, team_id)
    except CatalogNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except CatalogConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
