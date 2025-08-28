#!/usr/bin/env python3
"""
API routes for ASUKA OCPP Web UI
"""

import json
from flask import Blueprint, Response, current_app
from ..auth import login_required
from ..services.ocpp_service import OCPPService

api_bp = Blueprint('api', __name__)


@api_bp.get("/api/charger-status/<station_id>")
@login_required
def get_charger_status(station_id: str) -> Response:
    """Get charger status for a specific station."""
    try:
        status = OCPPService.get_charger_status(station_id)
        return Response(json.dumps({"status": status}), mimetype="application/json")
    except Exception as e:
        return Response(json.dumps({"error": str(e)}), mimetype="application/json")


@api_bp.get("/api/transactions/<station_id>")
@login_required
def get_transactions_for_station(station_id: str) -> Response:
    """Get active transactions for a specific station (for dropdowns)."""
    try:
        transactions = OCPPService.get_active_transactions_for_station(
            station_id)
        return Response(json.dumps(transactions), mimetype="application/json")
    except Exception as e:
        return Response(json.dumps({"error": str(e)}), mimetype="application/json")


@api_bp.get("/api/all-transactions/<station_id>")
@login_required
def get_all_transactions_for_station(station_id: str) -> Response:
    """Get all transactions for a specific station (active and inactive)."""
    try:
        transactions = OCPPService.get_transactions_for_station(station_id)
        return Response(json.dumps(transactions), mimetype="application/json")
    except Exception as e:
        return Response(json.dumps({"error": str(e)}), mimetype="application/json")


@api_bp.get("/api/meter-values/<station_id>")
@login_required
def get_meter_values(station_id: str) -> Response:
    """Get meter values for a specific station."""
    try:
        meter_values = OCPPService.get_meter_values(station_id)
        return Response(json.dumps(meter_values, default=str), mimetype="application/json")
    except Exception as e:
        return Response(json.dumps({"error": str(e)}), mimetype="application/json")


@api_bp.get("/api/composite-schedule/<station_id>")
@login_required
def get_composite_schedule_for_station(station_id: str) -> Response:
    """Get the latest composite schedule for a specific station."""
    try:
        from ..database import db_query

        schedule_rows = db_query(
            """
            SELECT 
                id,
                "stationId",
                "evseId",
                duration,
                "scheduleStart",
                "chargingRateUnit",
                "chargingSchedulePeriod"
            FROM "CompositeSchedules"
            WHERE "stationId" = %s
            ORDER BY "scheduleStart" DESC
            LIMIT 1
            """,
            (station_id,)
        )

        if not schedule_rows:
            return Response(json.dumps({"schedule": None, "periods": []}), mimetype="application/json")

        schedule = schedule_rows[0]

        # Parse charging schedule periods
        periods_json = schedule.get("chargingSchedulePeriod", "[]")
        if isinstance(periods_json, str):
            periods = json.loads(periods_json)
        else:
            periods = periods_json

        # Convert to serializable format
        serializable_schedule = {
            "id": schedule["id"],
            "stationId": schedule["stationId"],
            "evseId": schedule["evseId"],
            "duration": schedule["duration"],
            "scheduleStart": schedule["scheduleStart"].isoformat() if schedule["scheduleStart"] else None,
            "rateUnit": schedule["chargingRateUnit"],
            "periods": periods if isinstance(periods, list) else []
        }

        return Response(json.dumps({
            "schedule": serializable_schedule,
            "periods": serializable_schedule.get("periods", [])
        }, default=str), mimetype="application/json")
    except Exception as e:
        return Response(json.dumps({"error": str(e)}), mimetype="application/json")
