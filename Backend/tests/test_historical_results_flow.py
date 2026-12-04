from pathlib import Path
from uuid import uuid4

from app.models.competition import Competition
from app.models.dataset import Dataset
from app.models.match import Match
from app.models.season import Season
from app.models.team import Team


def test_historical_results_import_and_match_query(client, db_session):
    suffix = uuid4().hex[:10]
    team_names = {
        f"Test Alpha {suffix}",
        f"Test Beta {suffix}",
        f"Test Gamma {suffix}",
        f"Test Delta {suffix}",
        f"Test Epsilon {suffix}",
        f"Test Zeta {suffix}",
    }
    invalid_team_names = {
        f"Test Invalid Home {suffix}",
        f"Test Invalid Away {suffix}",
    }

    competition = Competition(
        name=f"Automated test competition {suffix}",
        country="Test",
    )
    db_session.add(competition)
    db_session.flush()

    season = Season(
        competition_id=competition.id,
        name=f"Automated test season {suffix}",
    )
    db_session.add(season)
    db_session.commit()

    first_home = f"Test Alpha {suffix}"
    first_away = f"Test Beta {suffix}"
    csv_content = (
        "match_date,home_team,away_team,home_score,away_score\n"
        f"2025-02-01,{first_home},{first_away},2,1\n"
        f"2025-02-02,Test Gamma {suffix},Test Delta {suffix},0,0\n"
        f"2025-02-03,Test Epsilon {suffix},Test Zeta {suffix},3,2\n"
        f"2025-02-04,Test Invalid Home {suffix},Test Invalid Away {suffix},invalid,0\n"
        f"2025-02-01,{first_home},{first_away},2,1\n"
    ).encode("utf-8")

    upload_response = client.post(
        "/api/datasets/upload",
        data={
            "name": f"Automated historical results {suffix}",
            "dataset_type": "historical_results",
            "competition_id": str(competition.id),
            "season_id": str(season.id),
        },
        files={
            "file": (
                f"historical-results-{suffix}.csv",
                csv_content,
                "text/csv",
            )
        },
    )

    assert upload_response.status_code == 200, upload_response.text
    dataset_id = upload_response.json()["id"]

    db_session.expire_all()
    dataset = db_session.get(Dataset, dataset_id)
    assert dataset is not None
    assert dataset.competition_id == competition.id
    assert dataset.season_id == season.id
    assert dataset.file_format == "csv"
    assert dataset.original_filename == f"historical-results-{suffix}.csv"
    assert Path(dataset.file_path).is_file()

    process_response = client.post(
        f"/api/datasets/{dataset_id}/process"
    )

    assert process_response.status_code == 200, process_response.text
    assert process_response.json() == {
        "dataset_id": dataset_id,
        "total_rows": 5,
        "imported_rows": 3,
        "rejected_rows": 1,
        "duplicate_rows": 1,
        "status": "processed",
        "errors": [],
    }

    db_session.expire_all()
    dataset = db_session.get(Dataset, dataset_id)
    assert dataset is not None
    assert dataset.total_rows == 5
    assert dataset.valid_rows == 3
    assert dataset.invalid_rows == 2
    assert dataset.status == "processed"

    teams = (
        db_session.query(Team)
        .filter(Team.competition_id == competition.id)
        .all()
    )
    assert {team.name for team in teams} == team_names
    assert not invalid_team_names.intersection(team.name for team in teams)

    matches = (
        db_session.query(Match)
        .filter(Match.dataset_id == dataset_id)
        .all()
    )
    assert len(matches) == 3
    assert all(match.season_id == season.id for match in matches)
    assert {
        (match.home_score, match.away_score)
        for match in matches
    } == {(2, 1), (0, 0), (3, 2)}

    matches_response = client.get(
        "/api/matches/",
        params={"season_id": season.id},
    )

    assert matches_response.status_code == 200, matches_response.text
    assert {
        (
            match["home_team"],
            match["away_team"],
            match["home_score"],
            match["away_score"],
            match["season_id"],
        )
        for match in matches_response.json()
    } == {
        (first_home, first_away, 2, 1, season.id),
        (f"Test Gamma {suffix}", f"Test Delta {suffix}", 0, 0, season.id),
        (f"Test Epsilon {suffix}", f"Test Zeta {suffix}", 3, 2, season.id),
    }

    repeated_process_response = client.post(
        f"/api/datasets/{dataset_id}/process"
    )
    assert repeated_process_response.status_code == 409
    assert (
        db_session.query(Match)
        .filter(Match.dataset_id == dataset_id)
        .count()
        == 3
    )
