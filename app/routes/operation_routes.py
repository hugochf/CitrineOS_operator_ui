#!/usr/bin/env python3
"""
Operation routes for ASUKA OCPP Web UI
"""

import json
import html
import urllib.parse
import requests
from flask import Blueprint, request, redirect, Response, current_app
from ..auth import login_required
from ..services.ocpp_service import OCPPService
from ..database import db_query, db_execute
from ..exceptions import APIError, DatabaseError, ValidationError

operation_bp = Blueprint('operation', __name__)


@operation_bp.post("/op/remote-start")
@login_required
def remote_start() -> Response:
    """Remote start transaction."""
    try:
        charge_box_id = request.form.get("chargeBoxId", "").strip()
        id_tag = request.form.get("idTag", "").strip()
        evse_id = int(request.form.get("evseId", "1"))
        remote_start_id = int(request.form.get("remoteStartId", "100"))

        result = OCPPService.remote_start(
            charge_box_id, id_tag, evse_id, remote_start_id)
        msg = str(result["response"])
        return redirect(f"/?success={msg}&tab=remote")
    except Exception as e:
        msg = f"ERROR: {str(e)}"
        return redirect(f"/?error={msg}&tab=remote")


@operation_bp.post("/op/remote-stop")
@login_required
def remote_stop() -> Response:
    """Remote stop transaction."""
    try:
        transaction_id = request.form.get("transactionId", "").strip()
        result = OCPPService.remote_stop(transaction_id)
        msg = str(result["response"])
        return redirect(f"/?success={msg}&tab=remote")
    except Exception as e:
        msg = f"ERROR: {str(e)}"
        return redirect(f"/?error={msg}&tab=remote")


@operation_bp.post("/op/reset-charger")
@login_required
def reset_charger() -> Response:
    """Reset charger."""
    try:
        station_id = request.form.get("stationId", "").strip()
        evse_id = int(request.form.get("evseId", "1"))
        reset_type = request.form.get("resetType", "Immediate")

        result = OCPPService.reset_charger(station_id, evse_id, reset_type)
        msg = str(result["response"])
        return redirect(f"/?success={msg}&tab=advanced")
    except Exception as e:
        msg = f"ERROR: {str(e)}"
        return redirect(f"/?error={msg}&tab=advanced")


@operation_bp.post("/op/unlock-connector")
@login_required
def unlock_connector() -> Response:
    """Unlock connector."""
    try:
        station_id = request.form.get("stationId", "").strip()
        evse_id = int(request.form.get("evseId", "1"))
        connector_id = int(request.form.get("connectorId", "1"))

        result = OCPPService.unlock_connector(
            station_id, evse_id, connector_id)
        msg = str(result["response"])
        return redirect(f"/?success={msg}&tab=advanced")
    except Exception as e:
        msg = f"ERROR: {str(e)}"
        return redirect(f"/?error={msg}&tab=advanced")


@operation_bp.post("/op/trigger-message")
@login_required
def trigger_message() -> Response:
    """Trigger message."""
    try:
        station_id = request.form.get("stationId", "").strip()
        evse_id = int(request.form.get("evseId", "1"))
        requested_message = request.form.get(
            "requestedMessage", "StatusNotification")

        result = OCPPService.trigger_message(
            station_id, evse_id, requested_message)
        msg = str(result["response"])
        return redirect(f"/?success={msg}&tab=advanced")
    except Exception as e:
        msg = f"ERROR: {str(e)}"
        return redirect(f"/?error={msg}&tab=advanced")


@operation_bp.post("/op/get-charging-profiles")
@login_required
def get_charging_profiles() -> Response:
    """Get charging profiles from a specific station."""
    try:
        import time
        from flask import jsonify

        station_id = request.form.get("stationId", "").strip()
        evse_id = int(request.form.get("evseId", "1"))
        purpose = request.form.get("purpose", "TxProfile")

        if not station_id:
            return jsonify({
                "success": False,
                "error": "Station ID is required"
            })

        # Generate request ID based on timestamp
        request_id = int(time.time())

        # Call the getChargingProfiles API
        url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/smartcharging/getChargingProfiles"
        params = {"identifier": station_id,
                  "tenantId": current_app.config['TENANT_ID']}
        body = {
            "stationId": station_id,
            "evseId": evse_id,
            "requestId": request_id,
            "chargingProfile": {
                "chargingProfilePurpose": purpose
            }
        }

        r = requests.post(url, params=params, json=body, timeout=20)
        r.raise_for_status()

        # Wait a moment for the charger to send back the schedule
        time.sleep(3)

        # Query the database for the latest charging schedule
        schedule_rows = db_query(
            """
            SELECT cs.*, cp."chargingProfilePurpose", cp."chargingProfileKind", cp."recurrencyKind"
            FROM "ChargingSchedules" cs
            INNER JOIN "ChargingProfiles" cp ON cs."chargingProfileDatabaseId" = cp."databaseId"
            WHERE cs."stationId" = %s
            ORDER BY cs."createdAt" DESC
            LIMIT 1
            """,
            (station_id,)
        )

        if not schedule_rows:
            return jsonify({
                "success": False,
                "error": f"No charging schedule found for station {station_id}"
            })

        schedule = schedule_rows[0]

        # Convert datetime and Decimal objects to strings for JSON serialization
        serializable_schedule = {}
        for key, value in schedule.items():
            if hasattr(value, 'isoformat'):  # datetime object
                serializable_schedule[key] = value.isoformat()
            elif hasattr(value, '__float__'):  # Decimal object
                serializable_schedule[key] = float(value)
            elif key == 'chargingSchedulePeriod' and isinstance(value, str):
                # Parse JSON string for charging schedule periods
                try:
                    serializable_schedule[key] = json.loads(value)
                except:
                    serializable_schedule[key] = value
            else:
                serializable_schedule[key] = value

        # Return the schedule data as JSON for the frontend to process
        return jsonify({
            "success": True,
            "schedule": serializable_schedule
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        })


@operation_bp.post("/op/change-availability")
@login_required
def change_availability() -> Response:
    """Change availability."""
    try:
        station_id = request.form.get("stationId", "").strip()
        evse_id = int(request.form.get("evseId", "1"))
        operational_status = request.form.get("operationalStatus", "Operative")

        result = OCPPService.change_availability(
            station_id, evse_id, operational_status)
        msg = str(result["response"])
        return redirect(f"/?success={msg}&tab=advanced")
    except Exception as e:
        msg = f"ERROR: {str(e)}"
        return redirect(f"/?error={msg}&tab=advanced")


@operation_bp.post("/op/update-firmware")
@login_required
def update_firmware() -> Response:
    """Update firmware."""
    try:
        station_id = request.form.get("stationId", "").strip()
        firmware_url = request.form.get("firmwareUrl", "").strip()
        retries = int(request.form.get("retries", "3"))
        retry_interval = int(request.form.get("retryInterval", "60"))
        retrieve_datetime = request.form.get("retrieveDateTime", "").strip()
        install_datetime = request.form.get("installDateTime", "").strip()

        result = OCPPService.update_firmware(
            station_id, firmware_url, retries, retry_interval,
            retrieve_datetime, install_datetime
        )

        msg = f"Firmware update command sent successfully to {station_id}!"
        return redirect(f"/?success={msg}&tab=firmware")
    except Exception as e:
        msg = f"ERROR: {str(e)}"
        return redirect(f"/?error={msg}&tab=firmware")


@operation_bp.post("/op/add-station")
@login_required
def add_station() -> Response:
    """Add new station."""
    station_id = request.form.get("stationId", "").strip()

    if not station_id:
        return redirect("/?error=Station ID is required&tab=stations")

    try:
        # Check if station already exists
        existing_station = db_query(
            '''
            SELECT id FROM "ChargingStations" 
            WHERE id = %s
            ''',
            (station_id,)
        )

        if existing_station:
            return redirect(f"/?error=Station {station_id} already exists&tab=stations")

        # Add to database
        db_execute(
            '''
            INSERT INTO "ChargingStations" (id, "isOnline", "protocol", "createdAt", "updatedAt")
            VALUES (%s, false, 'OCPP201', NOW(), NOW())
            ''',
            (station_id,)
        )
        db_msg = f"Station {station_id} created successfully"
    except Exception as e:
        return redirect(f"/?error=Database error: {str(e)}&tab=stations")

    # Call API
    url = f"{current_app.config['CORE_BASE_URL']}/data/configuration/boot"
    params = {"stationId": station_id}
    body = {
        "heartbeatInterval": 0,
        "bootRetryInterval": 0,
        "status": "Accepted",
        "getBaseReportOnPending": True,
        "setVariableIds": [0],
        "bootWithRejectedVariables": True
    }

    try:
        r = requests.put(url, params=params, json=body, timeout=20)
        r.raise_for_status()
        api_res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
            "status_code": r.status_code, "text": r.text
        }
        api_msg = f"API response: {api_res}"
    except Exception as e:
        api_msg = f"API error: {str(e)}"

    # Redirect back to stations tab with success message
    return redirect(f"/?success=Station {station_id} created successfully! API: {api_msg}&tab=stations")


@operation_bp.post("/op/remove-station")
@login_required
def remove_station() -> Response:
    """Remove station."""
    station_id = request.form.get("stationId", "").strip()

    if not station_id:
        return redirect("/?error=Station ID is required&tab=stations")

    # Delete from database
    try:
        db_execute(
            '''
            DELETE FROM "ChargingStations" 
            WHERE id = %s
            ''',
            (station_id,)
        )
        db_msg = f"Station {station_id} deleted from database"
    except Exception as e:
        db_msg = f"Database error: {str(e)}"

    # Call API
    url = f"{current_app.config['CORE_BASE_URL']}/data/configuration/boot"
    params = {"stationId": station_id}

    try:
        r = requests.delete(url, params=params, timeout=20)
        r.raise_for_status()
        api_res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
            "status_code": r.status_code, "text": r.text
        }
        api_msg = f"API response: {api_res}"
    except Exception as e:
        api_msg = f"API error: {str(e)}"

    msg = f"Database: {db_msg}\nAPI: {api_msg}"
    return redirect(f"/?success={msg}&tab=stations")


@operation_bp.post("/op/create-token")
@login_required
def create_token() -> Response:
    """Create ID token."""
    try:
        id_token = request.form.get("idToken", "").strip()
        typ = request.form.get("type", "ISO14443").strip()

        if not id_token:
            return redirect("/?error=ID Token is required&tab=tokens")

        # Check if token already exists
        existing_tokens = db_query('''
            SELECT id FROM "IdTokens" 
            WHERE "idToken" = %s AND "type" = %s
        ''', (id_token, typ))

        if existing_tokens:
            token_id = existing_tokens[0]['id']

            # Check if already authorized
            existing_auths = db_query('''
                SELECT a.id FROM "Authorizations" a
                WHERE a."idTokenId" = %s
            ''', (token_id,))

            if existing_auths:
                return redirect(f"/?error=ID token {id_token} already exists and is authorized&tab=tokens")
            else:
                # Create authorization for existing token
                db_execute('''
                    INSERT INTO "IdTokenInfos" ("status", "createdAt", "updatedAt")
                    VALUES ('Accepted', NOW(), NOW())
                ''')

                # Get the ID of the newly created IdTokenInfo
                id_token_infos = db_query('''
                    SELECT id FROM "IdTokenInfos" 
                    WHERE "status" = 'Accepted' 
                    ORDER BY "createdAt" DESC 
                    LIMIT 1
                ''')

                if id_token_infos:
                    id_token_info_id = id_token_infos[0]['id']
                    db_execute('''
                        INSERT INTO "Authorizations" ("idTokenId", "idTokenInfoId", "createdAt", "updatedAt")
                        VALUES (%s, %s, NOW(), NOW())
                    ''', (token_id, id_token_info_id))

                    return redirect(f"/?success=ID token {id_token} authorization created&tab=tokens")
        else:
            # Create new token
            db_execute('''
                INSERT INTO "IdTokens" ("idToken", "type", "createdAt", "updatedAt")
                VALUES (%s, %s, NOW(), NOW())
            ''', (id_token, typ))

            # Get the ID of the newly created token
            new_tokens = db_query('''
                SELECT id FROM "IdTokens" 
                WHERE "idToken" = %s AND "type" = %s
            ''', (id_token, typ))

            if new_tokens:
                new_token_id = new_tokens[0]['id']

                # Create IdTokenInfo
                db_execute('''
                    INSERT INTO "IdTokenInfos" ("status", "createdAt", "updatedAt")
                    VALUES ('Accepted', NOW(), NOW())
                ''')

                # Get the ID of the newly created IdTokenInfo
                id_token_infos = db_query('''
                    SELECT id FROM "IdTokenInfos" 
                    WHERE "status" = 'Accepted' 
                    ORDER BY "createdAt" DESC 
                    LIMIT 1
                ''')

                if id_token_infos:
                    id_token_info_id = id_token_infos[0]['id']

                    # Create authorization
                    db_execute('''
                        INSERT INTO "Authorizations" ("idTokenId", "idTokenInfoId", "createdAt", "updatedAt")
                        VALUES (%s, %s, NOW(), NOW())
                    ''', (new_token_id, id_token_info_id))

                    return redirect(f"/?success=ID token {id_token} created and authorized&tab=tokens")

        return redirect(f"/?error=Failed to create token {id_token}&tab=tokens")
    except Exception as e:
        return redirect(f"/?error=Database error: {urllib.parse.quote(str(e))}&tab=tokens")


@operation_bp.post("/op/create-reservation")
@login_required
def create_reservation() -> Response:
    """Create reservation."""
    try:
        station_id = request.form.get("stationId", "").strip()
        expiry_datetime = request.form.get("expiryDatetime", "").strip()
        id_token = request.form.get("idToken", "").strip()
        evse_id = int(request.form.get("evseId", "1"))

        if not station_id:
            return redirect("/?error=Station ID is required&tab=reservations")
        if not expiry_datetime:
            return redirect("/?error=Expiry date/time is required&tab=reservations")
        if not id_token:
            return redirect("/?error=ID Token is required&tab=reservations")

        url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/evdriver/reserveNow"
        params = {"identifier": station_id,
                  "tenantId": current_app.config['TENANT_ID']}
        body = {
            "id": 0,  # Let the system assign the ID
            "expiryDateTime": expiry_datetime,
            "idToken": {"idToken": id_token, "type": "ISO14443"},
            "evseId": evse_id
        }

        r = requests.post(url, params=params, json=body, timeout=20)
        r.raise_for_status()
        res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
            "status_code": r.status_code, "text": r.text
        }

        # Check if the reservation was successful
        reservation_success = False
        if isinstance(res, list) and len(res) > 0:
            first_response = res[0]
            if isinstance(first_response, dict):
                reservation_success = first_response.get('success', False)
        elif isinstance(res, dict):
            reservation_success = res.get('success', False)

        if reservation_success:
            return redirect(f"/?success=Reservation created successfully for station {station_id}&tab=reservations")
        else:
            error_msg = "Reservation failed"
            if isinstance(res, list) and len(res) > 0:
                payload = res[0].get('payload', '')
                if payload:
                    error_msg += f": {payload}"
            return redirect(f"/?error={error_msg}&tab=reservations")
    except Exception as e:
        return redirect(f"/?error=API error: {str(e)}&tab=reservations")


@operation_bp.post("/op/cancel-reservation")
@login_required
def cancel_reservation() -> Response:
    """Cancel reservation."""
    try:
        station_id = request.form.get("stationId", "").strip()
        database_id = int(request.form.get("reservationId", "1"))

        if not station_id:
            return redirect("/?error=Station ID is required&tab=reservations")
        if not database_id:
            return redirect("/?error=Reservation ID is required&tab=reservations")

        # First, get the API reservation ID from the database using databaseId
        reservation_rows = db_query('''
            SELECT id FROM "Reservations"
            WHERE "databaseId" = %s AND "stationId" = %s
        ''', (database_id, station_id))

        if not reservation_rows:
            return redirect(f"/?error=Reservation with database ID {database_id} not found&tab=reservations")

        # Get the actual API reservation ID
        api_reservation_id = reservation_rows[0]['id']

        # Cancel via API using the correct API ID
        url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/evdriver/cancelReservation"
        params = {"identifier": station_id,
                  "tenantId": current_app.config['TENANT_ID']}
        body = {"reservationId": api_reservation_id}

        r = requests.post(url, params=params, json=body, timeout=20)
        r.raise_for_status()
        res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
            "status_code": r.status_code, "text": r.text
        }

        # Check if the cancellation was successful
        cancel_success = False
        if isinstance(res, list) and len(res) > 0:
            first_response = res[0]
            if isinstance(first_response, dict):
                cancel_success = first_response.get('success', False)
        elif isinstance(res, dict):
            cancel_success = res.get('success', False)

        if cancel_success:
            # Then delete the record from the database using databaseId
            db_execute('''
                DELETE FROM "Reservations"
                WHERE "databaseId" = %s AND "stationId" = %s
            ''', (database_id, station_id))

            return redirect(f"/?success=Reservation {database_id} cancelled successfully&tab=reservations")
        else:
            error_msg = "Reservation cancellation failed"
            if isinstance(res, list) and len(res) > 0:
                payload = res[0].get('payload', '')
                if payload:
                    error_msg += f": {payload}"
            return redirect(f"/?error={error_msg}&tab=reservations")
    except Exception as e:
        return redirect(f"/?error=Error: {str(e)}&tab=reservations")


@operation_bp.post("/op/set-charging-profile")
@login_required
def set_charging_profile() -> Response:
    """Set charging profile."""
    try:
        station_id = request.form.get("stationId", "").strip()
        evse_id = int(request.form.get("evseId", "1"))
        transaction_id = request.form.get("transactionId", "").strip()
        purpose = request.form.get("purpose", "TxProfile")
        rate_unit = request.form.get("rateUnit", "A")
        profile_kind = request.form.get("profileKind", "Absolute")
        recurrency = request.form.get("recurrency", "None")
        start_schedule = request.form.get("startSchedule", "").strip()
        end_schedule = request.form.get("endSchedule", "").strip()
        periods_json = request.form.get("periods", "[]")

        if not station_id:
            return redirect("/?error=Station ID is required&tab=profiles")

        try:
            periods = json.loads(periods_json) if periods_json else []
        except json.JSONDecodeError:
            return redirect("/?error=Invalid periods format&tab=profiles")

        if not periods:
            return redirect("/?error=At least one charging period is required&tab=profiles")

        # Build charging profile payload
        schedule = {
            "id": 1,
            "chargingRateUnit": rate_unit,
            "chargingSchedulePeriod": periods,
            "minChargingRate": None
        }

        # Only add startSchedule if it's provided
        if start_schedule:
            schedule["startSchedule"] = start_schedule

        # Compute duration if both start and end provided
        if start_schedule and end_schedule:
            try:
                from datetime import datetime
                start_dt = datetime.fromisoformat(
                    start_schedule.replace('Z', '+00:00'))
                end_dt = datetime.fromisoformat(
                    end_schedule.replace('Z', '+00:00'))
                duration = int((end_dt - start_dt).total_seconds())
                if duration > 0:
                    schedule["duration"] = duration
            except Exception:
                pass

        charging_profile = {
            "id": 1,
            "chargingProfileId": 1,
            "stackLevel": 0,
            "chargingProfilePurpose": purpose,
            "chargingProfileKind": profile_kind,
            "chargingSchedule": [schedule]
        }

        # Add recurrency for Recurring profiles
        if profile_kind == "Recurring" and recurrency and recurrency != "None":
            charging_profile["recurrencyKind"] = recurrency

        # Add transaction ID if provided or required
        if transaction_id:
            charging_profile["transactionId"] = transaction_id
        elif purpose == "TxProfile":
            # For TxProfile, we need a transaction ID, so use a default one
            charging_profile["transactionId"] = "1"

        url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/smartcharging/setChargingProfile"
        params = {"identifier": station_id,
                  "tenantId": current_app.config['TENANT_ID']}
        body = {
            "evseId": evse_id,
            "chargingProfile": charging_profile
        }

        r = requests.post(url, params=params, json=body, timeout=20)
        r.raise_for_status()
        res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
            "status_code": r.status_code, "text": r.text
        }

        # Check if successful
        success = False
        if isinstance(res, list) and len(res) > 0:
            first_response = res[0]
            if isinstance(first_response, dict):
                success = first_response.get('success', False)
        elif isinstance(res, dict):
            success = res.get('success', False)

        if success:
            return redirect(f"/?success=Charging profile set successfully for station {station_id}&tab=profiles")
        else:
            error_msg = "Failed to set charging profile"
            if isinstance(res, list) and len(res) > 0:
                payload = res[0].get('payload', '')
                if payload:
                    error_msg += f": {payload}"
            return redirect(f"/?error={error_msg}&tab=profiles")
    except Exception as e:
        return redirect(f"/?error=API error: {str(e)}&tab=profiles")


@operation_bp.post("/op/clear-charging-profile")
@login_required
def clear_charging_profile() -> Response:
    """Clear charging profile."""
    try:
        station_id = request.form.get("stationId", "").strip()
        evse_id = int(request.form.get("evseId", "1"))
        transaction_id = request.form.get("transactionId", "").strip()
        purpose = request.form.get("purpose", "TxProfile")

        if not station_id:
            return redirect("/?error=Station ID is required&tab=profiles")

        # Build clear payload
        body = {
            "evseId": evse_id,
        }

        if transaction_id:
            body["chargingProfileCriteria"] = {
                "chargingProfilePurpose": purpose,
                "transactionId": transaction_id
            }
        else:
            body["chargingProfileCriteria"] = {
                "chargingProfilePurpose": purpose
            }

        url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/smartcharging/clearChargingProfile"
        params = {"identifier": station_id,
                  "tenantId": current_app.config['TENANT_ID']}

        r = requests.post(url, params=params, json=body, timeout=20)
        r.raise_for_status()
        res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
            "status_code": r.status_code, "text": r.text
        }

        # Check if successful
        success = False
        if isinstance(res, list) and len(res) > 0:
            first_response = res[0]
            if isinstance(first_response, dict):
                success = first_response.get('success', False)
        elif isinstance(res, dict):
            success = res.get('success', False)

        if success:
            return redirect(f"/?success=Charging profile cleared successfully for station {station_id}&tab=profiles")
        else:
            error_msg = "Failed to clear charging profile"
            if isinstance(res, list) and len(res) > 0:
                payload = res[0].get('payload', '')
                if payload:
                    error_msg += f": {payload}"
            return redirect(f"/?error={error_msg}&tab=profiles")
    except Exception as e:
        return redirect(f"/?error=API error: {str(e)}&tab=profiles")


@operation_bp.post("/op/start-transaction-with-profile")
@login_required
def start_transaction_with_profile() -> Response:
    """Start transaction with profile."""
    try:
        station_id = request.form.get("stationId", "").strip()
        evse_id = int(request.form.get("evseId", "1"))
        id_token = request.form.get("idToken", "").strip()
        remote_start_id = int(request.form.get("remoteStartId", "100"))
        purpose = request.form.get("purpose", "TxProfile")
        rate_unit = request.form.get("rateUnit", "A")
        profile_kind = request.form.get("profileKind", "Absolute")
        recurrency = request.form.get("recurrency", "None")
        start_schedule = request.form.get("startSchedule", "").strip()
        end_schedule = request.form.get("endSchedule", "").strip()
        periods_json = request.form.get("periods", "[]")

        if not station_id:
            return redirect("/?error=Station ID is required&tab=profiles")

        if not id_token:
            return redirect("/?error=ID Token is required&tab=profiles")

        try:
            periods = json.loads(periods_json) if periods_json else []
        except json.JSONDecodeError:
            return redirect("/?error=Invalid periods format&tab=profiles")

        if not periods:
            return redirect("/?error=At least one charging period is required&tab=profiles")

        # Build charging profile payload (same as set profile)
        schedule = {
            "id": 1,
            "startSchedule": start_schedule if start_schedule else None,
            "chargingRateUnit": rate_unit,
            "chargingSchedulePeriod": periods,
            "minChargingRate": None
        }

        # Compute duration if both start and end provided
        if start_schedule and end_schedule:
            try:
                from datetime import datetime
                start_dt = datetime.fromisoformat(
                    start_schedule.replace('Z', '+00:00'))
                end_dt = datetime.fromisoformat(
                    end_schedule.replace('Z', '+00:00'))
                duration = int((end_dt - start_dt).total_seconds())
                if duration > 0:
                    schedule["duration"] = duration
            except Exception:
                pass

        charging_profile = {
            "id": 1,
            "stackLevel": 0,
            "chargingProfilePurpose": purpose,
            "chargingProfileKind": profile_kind,
            "chargingSchedule": [schedule]
        }

        # Add recurrency for Recurring profiles
        if profile_kind == "Recurring" and recurrency and recurrency != "None":
            charging_profile["recurrencyKind"] = recurrency

        # Start transaction with profile
        url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/evdriver/requestStartTransaction"
        params = {"identifier": station_id,
                  "tenantId": current_app.config['TENANT_ID']}
        body = {
            "stationId": station_id,
            "evseId": evse_id,
            "remoteStartId": remote_start_id,
            "idToken": {"idToken": id_token, "type": "ISO14443"},
            "chargingProfile": charging_profile
        }

        r = requests.post(url, params=params, json=body, timeout=20)
        r.raise_for_status()
        res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
            "status_code": r.status_code, "text": r.text
        }

        # Check if successful
        success = False
        if isinstance(res, list) and len(res) > 0:
            first_response = res[0]
            if isinstance(first_response, dict):
                success = first_response.get('success', False)
        elif isinstance(res, dict):
            success = res.get('success', False)

        if success:
            return redirect(f"/?success=Transaction started with profile for station {station_id}&tab=profiles")
        else:
            error_msg = "Failed to start transaction with profile"
            if isinstance(res, list) and len(res) > 0:
                payload = res[0].get('payload', '')
                if payload:
                    error_msg += f": {payload}"
            return redirect(f"/?error={error_msg}&tab=profiles")
    except Exception as e:
        return redirect(f"/?error=API error: {str(e)}&tab=profiles")


@operation_bp.post("/op/get-composite-schedule")
@login_required
def get_composite_schedule() -> Response:
    """Get composite schedule."""
    try:
        station_id = request.form.get("stationId", "").strip()
        evse_id = int(request.form.get("evseId", "1"))
        duration = int(request.form.get("duration", "3600"))
        charging_rate_unit = request.form.get("chargingRateUnit", "A")
        request_id = int(request.form.get("requestId", "2001"))

        if not station_id:
            return redirect("/?error=Station ID is required&tab=schedule")

        url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/smartcharging/getCompositeSchedule"
        params = {"identifier": station_id,
                  "tenantId": current_app.config['TENANT_ID']}
        body = {
            "evseId": evse_id,
            "duration": duration,
            "chargingRateUnit": charging_rate_unit,
            "requestId": request_id
        }

        r = requests.post(url, params=params, json=body, timeout=20)
        r.raise_for_status()
        res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
            "status_code": r.status_code, "text": r.text
        }

        msg = f"Composite schedule request sent successfully to {station_id}"
        return redirect(f"/?success={msg}&tab=schedule")
    except Exception as e:
        return redirect(f"/?error=Composite schedule request failed: {str(e)}&tab=schedule")


@operation_bp.post("/op/delete-token")
@login_required
def delete_token() -> Response:
    """Delete ID token."""
    try:
        id_token = request.form.get("idToken", "").strip()

        if not id_token:
            return redirect("/?error=ID Token is required&tab=tokens")

        # Find the ID token
        token_records = db_query('''
            SELECT id, "type" FROM "IdTokens" 
            WHERE "idToken" = %s
        ''', (id_token,))

        if not token_records:
            return redirect(f"/?error=ID token {id_token} not found&tab=tokens")

        token_id = token_records[0]['id']

        # Find the authorization record
        auth_records = db_query('''
            SELECT "idTokenInfoId" FROM "Authorizations"
            WHERE "idTokenId" = %s
        ''', (token_id,))

        if auth_records:
            id_token_info_id = auth_records[0]['idTokenInfoId']

            # Delete from Authorizations first
            db_execute('''
                DELETE FROM "Authorizations" 
                WHERE "idTokenId" = %s
            ''', (token_id,))

            # Delete from IdTokenInfos
            db_execute('''
                DELETE FROM "IdTokenInfos" 
                WHERE id = %s
            ''', (id_token_info_id,))

        # Delete from IdTokens
        db_execute('''
            DELETE FROM "IdTokens" 
            WHERE id = %s
        ''', (token_id,))

        return redirect(f"/?success=ID token {id_token} deleted successfully&tab=tokens")
    except Exception as e:
        return redirect(f"/?error=Database error: {urllib.parse.quote(str(e))}&tab=tokens")
