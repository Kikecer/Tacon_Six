
from datetime import date, datetime, time, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, aliased

from app.database.connection import get_db
from app.models.match import Match
from app.models.team import Team


router = APIRouter(prefix="/matches", tags=["Matches"])


@router.get("/")
def get_matches(
    season_id: int | None = None,
    team_id: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    HomeTeam = aliased(Team)
    AwayTeam = aliased(Team)

    query = (
        db.query(
            Match.id,
            Match.match_date,
            Match.home_score,
            Match.away_score,
            Match.status,
            Match.season_id,
            HomeTeam.name.label("home_team"),
            AwayTeam.name.label("away_team"),
        )
        .join(HomeTeam, Match.home_team_id == HomeTeam.id)
        .join(AwayTeam, Match.away_team_id == AwayTeam.id)
    )

    if season_id is not None:
        query = query.filter(Match.season_id == season_id)

    if team_id is not None:
        query = query.filter(
            (Match.home_team_id == team_id)
            | (Match.away_team_id == team_id)
        )

    if start_date is not None:
        start_datetime = datetime.combine(
            start_date, time.min, tzinfo=timezone.utc
        )
        query = query.filter(Match.match_date >= start_datetime)

    if end_date is not None:
        end_datetime = datetime.combine(
            end_date, time.max, tzinfo=timezone.utc
        )
        query = query.filter(Match.match_date <= end_datetime)

    matches = (
        query.order_by(Match.match_date.desc(), Match.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return [
        {
            "id": match.id,
            "match_date": match.match_date,
            "home_team": match.home_team,
            "away_team": match.away_team,
            "home_score": match.home_score,
            "away_score": match.away_score,
            "status": match.status,
            "season_id": match.season_id,
        }
        for match in matches
    ]
