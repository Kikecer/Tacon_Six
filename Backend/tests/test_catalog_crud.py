from uuid import uuid4

from app.models.competition import Competition
from app.models.match import Match
from app.models.season import Season
from app.models.team import Team


def test_catalog_create_read_update_and_list(client, db_session):
    suffix = uuid4().hex[:10]

    competition_response = client.post(
        "/api/competitions",
        json={
            "name": f"CRUD Competition {suffix}",
            "country": "Test",
            "is_active": True,
        },
    )
    assert competition_response.status_code == 201, competition_response.text
    competition = competition_response.json()
    competition_id = competition["id"]

    assert client.get(
        f"/api/competitions/{competition_id}"
    ).json()["name"] == f"CRUD Competition {suffix}"
    assert any(
        item["id"] == competition_id
        for item in client.get("/api/competitions").json()
    )

    update_response = client.patch(
        f"/api/competitions/{competition_id}",
        json={"country": "Updated"},
    )
    assert update_response.status_code == 200, update_response.text
    assert update_response.json()["country"] == "Updated"

    season_response = client.post(
        "/api/seasons",
        json={
            "competition_id": competition_id,
            "name": f"Season {suffix}",
            "is_current": True,
        },
    )
    assert season_response.status_code == 201, season_response.text
    season_id = season_response.json()["id"]
    assert season_response.json()["competition_id"] == competition_id
    assert client.get(
        "/api/seasons",
        params={"competition_id": competition_id},
    ).json()[0]["id"] == season_id

    season_update = client.patch(
        f"/api/seasons/{season_id}",
        json={"name": f"Updated Season {suffix}"},
    )
    assert season_update.status_code == 200, season_update.text
    assert season_update.json()["name"] == f"Updated Season {suffix}"

    team_response = client.post(
        "/api/teams",
        json={
            "name": f"CRUD Team {suffix}",
            "competition_id": competition_id,
            "city": "Test City",
        },
    )
    assert team_response.status_code == 201, team_response.text
    team_id = team_response.json()["id"]
    assert team_response.json()["competition_id"] == competition_id
    assert client.get(
        "/api/teams",
        params={"competition_id": competition_id},
    ).json()[0]["id"] == team_id

    team_update = client.patch(
        f"/api/teams/{team_id}",
        json={"city": "New City"},
    )
    assert team_update.status_code == 200, team_update.text
    assert team_update.json()["city"] == "New City"

    db_session.expire_all()
    assert db_session.get(Competition, competition_id) is not None
    assert db_session.get(Season, season_id).competition_id == competition_id
    assert db_session.get(Team, team_id).competition_id == competition_id


def test_catalog_rejects_invalid_relationships_names_and_duplicates(client):
    suffix = uuid4().hex[:10]
    invalid_competition_id = 99999999

    assert client.post(
        "/api/competitions",
        json={"name": "   "},
    ).status_code == 422

    assert client.post(
        "/api/seasons",
        json={
            "competition_id": invalid_competition_id,
            "name": f"Season {suffix}",
        },
    ).status_code == 404

    competition_response = client.post(
        "/api/competitions",
        json={"name": f"Duplicate Competition {suffix}"},
    )
    assert competition_response.status_code == 201
    competition_id = competition_response.json()["id"]

    first_season = {
        "competition_id": competition_id,
        "name": f"Unique Season {suffix}",
    }
    assert client.post("/api/seasons", json=first_season).status_code == 201
    assert client.post("/api/seasons", json=first_season).status_code == 409

    assert client.post(
        "/api/teams",
        json={
            "name": f"Orphan Team {suffix}",
            "competition_id": invalid_competition_id,
        },
    ).status_code == 404

    team = {
        "name": f"Duplicate Team {suffix}",
        "competition_id": competition_id,
    }
    assert client.post("/api/teams", json=team).status_code == 201
    duplicate_team = {
        **team,
        "name": f"  duplicate team {suffix}  ",
    }
    assert client.post("/api/teams", json=duplicate_team).status_code == 409


def test_catalog_deletes_unreferenced_rows_and_blocks_referenced_rows(
    client,
    db_session,
):
    suffix = uuid4().hex[:10]
    competition_response = client.post(
        "/api/competitions",
        json={"name": f"Delete Competition {suffix}"},
    )
    assert competition_response.status_code == 201
    competition_id = competition_response.json()["id"]

    season_response = client.post(
        "/api/seasons",
        json={
            "competition_id": competition_id,
            "name": f"Delete Season {suffix}",
        },
    )
    assert season_response.status_code == 201
    season_id = season_response.json()["id"]

    home_response = client.post(
        "/api/teams",
        json={
            "name": f"Delete Home {suffix}",
            "competition_id": competition_id,
        },
    )
    away_response = client.post(
        "/api/teams",
        json={
            "name": f"Delete Away {suffix}",
            "competition_id": competition_id,
        },
    )
    assert home_response.status_code == 201
    assert away_response.status_code == 201
    home_id = home_response.json()["id"]
    away_id = away_response.json()["id"]

    assert client.delete(
        f"/api/competitions/{competition_id}"
    ).status_code == 409
    assert client.delete(f"/api/seasons/{season_id}").status_code == 204
    assert client.delete(f"/api/teams/{home_id}").status_code == 204
    assert client.delete(f"/api/teams/{away_id}").status_code == 204

    final_season = client.post(
        "/api/seasons",
        json={
            "competition_id": competition_id,
            "name": f"Referenced Season {suffix}",
        },
    )
    final_home = client.post(
        "/api/teams",
        json={
            "name": f"Referenced Home {suffix}",
            "competition_id": competition_id,
        },
    )
    final_away = client.post(
        "/api/teams",
        json={
            "name": f"Referenced Away {suffix}",
            "competition_id": competition_id,
        },
    )
    assert final_season.status_code == 201
    assert final_home.status_code == 201
    assert final_away.status_code == 201

    db_session.add(
        Match(
            season_id=final_season.json()["id"],
            home_team_id=final_home.json()["id"],
            away_team_id=final_away.json()["id"],
            home_score=1,
            away_score=0,
            status="completed",
        )
    )
    db_session.commit()

    assert client.delete(
        f"/api/seasons/{final_season.json()['id']}"
    ).status_code == 409
    assert client.delete(
        f"/api/teams/{final_home.json()['id']}"
    ).status_code == 409
    assert client.delete(
        f"/api/competitions/{competition_id}"
    ).status_code == 409
