#!/usr/bin/env python3
"""
OCPP Service - Business logic for OCPP operations
"""

import json
import logging as std_logging
import time
from typing import Dict, Any, List, Optional
import requests
from flask import current_app

from ..database import db_query, db_execute
from ..exceptions import APIError, DatabaseError, ValidationError
from ..validators import (
    validate_station_id, validate_id_token, validate_evse_id,
    validate_transaction_id, validate_url, validate_positive_integer
)

logger = std_logging.getLogger(__name__)


class OCPPService:
    """Service class for OCPP operations"""

    @staticmethod
    def get_station_ids(conn) -> List[str]:
        """Get list of station IDs."""
        try:
            station_rows = db_query(
                """
                SELECT id
                FROM "ChargingStations"
                ORDER BY "createdAt" DESC
                LIMIT 50
                """
            )
            return [r['id'] for r in station_rows]
        except Exception as e:
            logger.error(f"Get station IDs failed: {e}")
            return []

    @staticmethod
    def get_id_token_list(conn) -> List[str]:
        """Get list of authorized ID tokens."""
        try:
            id_tokens = db_query(
                """
                SELECT DISTINCT ON (it."idToken") it."idToken"
                FROM "IdTokens" it
                INNER JOIN "Authorizations" a ON it.id = a."idTokenId"
                INNER JOIN "IdTokenInfos" iti ON a."idTokenInfoId" = iti.id
                WHERE it."idToken" IS NOT NULL AND iti."status" = 'Accepted'
                ORDER BY it."idToken", it."updatedAt" DESC
                LIMIT 200
                """
            )
            return [r['idToken'] for r in id_tokens]
        except Exception as e:
            logger.error(f"Get ID token list failed: {e}")
            return []

    @staticmethod
    def get_transaction_list(conn) -> List[tuple]:
        """Get list of active transactions (for dropdowns)."""
        try:
            recent_transactions = db_query(
                """
                SELECT "transactionId", "stationId", "createdAt", "isActive", "chargingState"
                FROM "Transactions"
                WHERE "isActive" = true
                ORDER BY "createdAt" DESC
                LIMIT 50
                """
            )
            return [(r['transactionId'], f"{r['transactionId'][:8]}... ({r['stationId']}) - {r['chargingState']}") for r in recent_transactions]
        except Exception as e:
            logger.error(f"Get transaction list failed: {e}")
            return []

    @staticmethod
    def get_station_rows(conn) -> List[Dict[str, Any]]:
        """Get station rows with detailed information."""
        try:
            station_rows = db_query(
                """
                SELECT 
                    cs.id,
                    cs."isOnline" as "isOnline",
                    cs."protocol" as "protocol",
                    cs."createdAt" as "createdAt",
                    b."lastBootTime" as "lastBootTime",
                    COALESCE(sn."connectorStatus", 'Unknown') as "connectorStatus"
                FROM "ChargingStations" cs
                LEFT JOIN "Boots" b ON cs.id = b.id
                LEFT JOIN (
                    SELECT DISTINCT ON ("stationId") 
                        "stationId", 
                        "connectorStatus"
                    FROM "StatusNotifications"
                    WHERE "evseId" = 1
                    ORDER BY "stationId", "timestamp" DESC
                ) sn ON cs.id = sn."stationId"
                ORDER BY cs."createdAt" DESC
                LIMIT 50
                """
            )
            return station_rows
        except Exception as e:
            logger.error(f"Get station rows failed: {e}")
            return []

    @staticmethod
    def get_auth_rows(conn) -> List[Dict[str, Any]]:
        """Get authorization rows."""
        try:
            auth_rows = db_query(
                """
                SELECT 
                    it."idToken" as token,
                    it."type" as tokentype,
                    it."createdAt" as created_utc,
                    CASE 
                        WHEN a.id IS NOT NULL AND iti."status" = 'Accepted' THEN 'Authorized'
                        WHEN a.id IS NOT NULL THEN 'Pending'
                        ELSE 'Not Authorized'
                    END as status
                FROM "IdTokens" it
                LEFT JOIN "Authorizations" a ON it.id = a."idTokenId"
                LEFT JOIN "IdTokenInfos" iti ON a."idTokenInfoId" = iti.id
                WHERE it."idToken" IS NOT NULL
                ORDER BY it."createdAt" DESC
                LIMIT 50
                """
            )
            return auth_rows
        except Exception as e:
            logger.error(f"Get auth rows failed: {e}")
            return []

    @staticmethod
    def get_tx_rows(conn) -> List[Dict[str, Any]]:
        """Get transaction rows (recent transactions including inactive)."""
        try:
            tx_rows = db_query(
                """
                SELECT
                    "transactionId" as id,
                    "stationId" as stationid,
                    "remoteStartId" as idtokenid,
                    "createdAt" as start_utc,
                    "chargingState" as status,
                    "isActive" as is_active
                FROM "Transactions"
                ORDER BY "createdAt" DESC
                LIMIT 50
                """
            )
            return tx_rows
        except Exception as e:
            logger.error(f"Get transaction rows failed: {e}")
            return []

    @staticmethod
    def get_reservation_rows(conn) -> List[Dict[str, Any]]:
        """Get reservation rows."""
        try:
            reservation_rows = db_query(
                """
                SELECT
                    "databaseId",
                    "stationId",
                    "evseId",
                    "idToken",
                    "expiryDateTime",
                    "reserveStatus",
                    "createdAt"
                FROM "Reservations"
                ORDER BY "createdAt" DESC
                LIMIT 100
                """
            )
            return reservation_rows
        except Exception as e:
            logger.error(f"Get reservation rows failed: {e}")
            return []

    @staticmethod
    def remote_start(charge_box_id: str, id_tag: str, evse_id: int, remote_start_id: int) -> Dict[str, Any]:
        """Remote start transaction."""
        try:
            charge_box_id = validate_station_id(charge_box_id)
            id_tag = validate_id_token(id_tag)
            evse_id = validate_evse_id(str(evse_id))
            remote_start_id = validate_positive_integer(
                str(remote_start_id), "Remote Start ID")

            url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/evdriver/requestStartTransaction"
            params = {"identifier": charge_box_id,
                      "tenantId": current_app.config['TENANT_ID']}
            body = {
                "stationId": charge_box_id,
                "evseId": evse_id,
                "remoteStartId": remote_start_id,
                "idToken": {"idToken": id_tag, "type": "ISO14443"},
            }

            logger.info(
                f"Sending remote start request to {charge_box_id}: {body}")
            r = requests.post(url, params=params, json=body, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Remote start response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Remote start failed: {e}")
            raise APIError(f"Remote start failed: {str(e)}")

    @staticmethod
    def remote_stop(transaction_id: str) -> Dict[str, Any]:
        """Remote stop transaction."""
        try:
            transaction_id = validate_transaction_id(transaction_id)

            # Get station ID from transaction
            tx_rows = db_query(
                """
                SELECT "stationId"
                FROM "Transactions"
                WHERE "transactionId" = %s
                LIMIT 1
                """,
                (transaction_id,)
            )

            if not tx_rows:
                raise ValidationError(
                    f"Transaction {transaction_id} not found")

            station_id = tx_rows[0]["stationId"]

            url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/evdriver/requestStopTransaction"
            params = {"identifier": station_id,
                      "tenantId": current_app.config['TENANT_ID']}
            body = {"transactionId": transaction_id}

            logger.info(
                f"Sending remote stop request for transaction {transaction_id}")
            r = requests.post(url, params=params, json=body, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Remote stop response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Remote stop failed: {e}")
            raise APIError(f"Remote stop failed: {str(e)}")

    @staticmethod
    def add_station(station_id: str) -> Dict[str, Any]:
        """Add a new charging station."""
        try:
            station_id = validate_station_id(station_id)

            # Add to database
            db_execute(
                """
                INSERT INTO "ChargingStations" (id, "isOnline", "protocol", "createdAt", "updatedAt")
                VALUES (%s, false, 'OCPP201', NOW(), NOW())
                ON CONFLICT (id) DO NOTHING
                """,
                (station_id,)
            )

            # Add to core server
            url = f"{current_app.config['CORE_BASE_URL']}/data/evdriver/chargingstation"
            params = {"tenantId": current_app.config['TENANT_ID']}
            body = {"id": station_id}

            logger.info(f"Adding station {station_id} to core server")
            r = requests.post(url, params=params, json=body, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Add station response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Add station failed: {e}")
            raise APIError(f"Add station failed: {str(e)}")

    @staticmethod
    def delete_station(station_id: str) -> Dict[str, Any]:
        """Delete a charging station."""
        try:
            station_id = validate_station_id(station_id)

            # Delete from database
            db_execute(
                """
                DELETE FROM "ChargingStations"
                WHERE id = %s
                """,
                (station_id,)
            )

            # Delete from core server
            url = f"{current_app.config['CORE_BASE_URL']}/data/evdriver/chargingstation/{station_id}"
            params = {"tenantId": current_app.config['TENANT_ID']}

            logger.info(f"Deleting station {station_id} from core server")
            r = requests.delete(url, params=params, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Delete station response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Delete station failed: {e}")
            raise APIError(f"Delete station failed: {str(e)}")

    @staticmethod
    def create_reservation(station_id: str, evse_id: int, id_token: str, expiry_datetime: str) -> Dict[str, Any]:
        """Create a reservation."""
        try:
            station_id = validate_station_id(station_id)
            evse_id = validate_evse_id(str(evse_id))
            id_token = validate_id_token(id_token)

            url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/evdriver/reserveNow"
            params = {"identifier": station_id,
                      "tenantId": current_app.config['TENANT_ID']}
            body = {
                "id": 0,  # Let the system assign the ID
                "expiryDateTime": expiry_datetime,
                "idToken": {"idToken": id_token, "type": "ISO14443"},
                "evseId": evse_id
            }

            logger.info(f"Creating reservation for {station_id}: {body}")
            r = requests.post(url, params=params, json=body, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Create reservation response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Create reservation failed: {e}")
            raise APIError(f"Create reservation failed: {str(e)}")

    @staticmethod
    def cancel_reservation(station_id: str, reservation_id: str) -> Dict[str, Any]:
        """Cancel a reservation."""
        try:
            station_id = validate_station_id(station_id)

            url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/evdriver/cancelReservation"
            params = {"identifier": station_id,
                      "tenantId": current_app.config['TENANT_ID']}
            body = {"reservationId": int(reservation_id)}

            logger.info(
                f"Canceling reservation {reservation_id} for {station_id}")
            r = requests.post(url, params=params, json=body, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Cancel reservation response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Cancel reservation failed: {e}")
            raise APIError(f"Cancel reservation failed: {str(e)}")

    @staticmethod
    def set_charging_profile(station_id: str, evse_id: int, transaction_id: str, purpose: str,
                             rate_unit: str, profile_kind: str, recurrency: str, start_schedule: str,
                             end_schedule: str, periods: str) -> Dict[str, Any]:
        """Set charging profile."""
        try:
            station_id = validate_station_id(station_id)
            evse_id = validate_evse_id(str(evse_id))

            url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/smartcharging/setChargingProfile"
            params = {"identifier": station_id,
                      "tenantId": current_app.config['TENANT_ID']}
            body = {
                "evseId": evse_id,
                "chargingProfile": {
                    "chargingProfilePurpose": purpose,
                    "chargingProfileKind": profile_kind,
                    "recurrencyKind": recurrency,
                    "validFrom": start_schedule if start_schedule else None,
                    "validTo": end_schedule if end_schedule else None,
                    "chargingSchedule": {
                        "duration": 0,
                        "startSchedule": start_schedule if start_schedule else None,
                        "chargingRateUnit": rate_unit,
                        "chargingSchedulePeriod": json.loads(periods)
                    }
                }
            }

            logger.info(f"Setting charging profile for {station_id}: {body}")
            r = requests.post(url, params=params, json=body, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Set charging profile response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Set charging profile failed: {e}")
            raise APIError(f"Set charging profile failed: {str(e)}")

    @staticmethod
    def clear_charging_profile(station_id: str, evse_id: int, transaction_id: str, purpose: str) -> Dict[str, Any]:
        """Clear charging profile."""
        try:
            station_id = validate_station_id(station_id)
            evse_id = validate_evse_id(str(evse_id))

            url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/smartcharging/clearChargingProfile"
            params = {"identifier": station_id,
                      "tenantId": current_app.config['TENANT_ID']}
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

            logger.info(f"Clearing charging profile for {station_id}: {body}")
            r = requests.post(url, params=params, json=body, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Clear charging profile response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Clear charging profile failed: {e}")
            raise APIError(f"Clear charging profile failed: {str(e)}")

    @staticmethod
    def start_transaction_with_profile(station_id: str, evse_id: int, id_token: str, remote_start_id: int,
                                       purpose: str, rate_unit: str, profile_kind: str, recurrency: str,
                                       start_schedule: str, end_schedule: str, periods: str) -> Dict[str, Any]:
        """Start transaction with charging profile."""
        try:
            station_id = validate_station_id(station_id)
            evse_id = validate_evse_id(str(evse_id))
            id_token = validate_id_token(id_token)
            remote_start_id = validate_positive_integer(
                str(remote_start_id), "Remote Start ID")

            url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/evdriver/requestStartTransaction"
            params = {"identifier": station_id,
                      "tenantId": current_app.config['TENANT_ID']}
            body = {
                "stationId": station_id,
                "evseId": evse_id,
                "remoteStartId": remote_start_id,
                "idToken": {"idToken": id_token, "type": "ISO14443"},
                "chargingProfile": {
                    "purpose": purpose,
                    "rateUnit": rate_unit,
                    "profileKind": profile_kind,
                    "recurrency": recurrency,
                    "startSchedule": start_schedule if start_schedule else None,
                    "endSchedule": end_schedule if end_schedule else None,
                    "chargingSchedule": {
                        "duration": 0,
                        "startSchedule": start_schedule if start_schedule else None,
                        "chargingRateUnit": rate_unit,
                        "chargingSchedulePeriod": json.loads(periods)
                    }
                }
            }

            logger.info(
                f"Starting transaction with profile for {station_id}: {body}")
            r = requests.post(url, params=params, json=body, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Start transaction with profile response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Start transaction with profile failed: {e}")
            raise APIError(f"Start transaction with profile failed: {str(e)}")

    @staticmethod
    def get_composite_schedule(station_id: str, evse_id: int, duration: int, charging_rate_unit: str,
                               request_id: int) -> Dict[str, Any]:
        """Get composite schedule."""
        try:
            station_id = validate_station_id(station_id)
            evse_id = validate_evse_id(str(evse_id))

            url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/smartcharging/getCompositeSchedule"
            params = {"identifier": station_id,
                      "tenantId": current_app.config['TENANT_ID']}
            body = {
                "evseId": evse_id,
                "duration": duration,
                "chargingRateUnit": charging_rate_unit,
                "requestId": request_id
            }

            logger.info(f"Getting composite schedule for {station_id}: {body}")
            r = requests.post(url, params=params, json=body, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Get composite schedule response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Get composite schedule failed: {e}")
            raise APIError(f"Get composite schedule failed: {str(e)}")

    @staticmethod
    def reset_charger(station_id: str, evse_id: int, reset_type: str) -> Dict[str, Any]:
        """Reset charger."""
        try:
            station_id = validate_station_id(station_id)
            evse_id = validate_evse_id(str(evse_id))

            url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/configuration/reset"
            params = {"identifier": station_id,
                      "tenantId": current_app.config['TENANT_ID']}
            body = {
                "type": reset_type,
                "evseId": evse_id
            }

            logger.info(f"Resetting charger {station_id}: {body}")
            r = requests.post(url, params=params, json=body, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Reset charger response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Reset charger failed: {e}")
            raise APIError(f"Reset charger failed: {str(e)}")

    @staticmethod
    def unlock_connector(station_id: str, evse_id: int, connector_id: int) -> Dict[str, Any]:
        """Unlock connector."""
        try:
            station_id = validate_station_id(station_id)
            evse_id = validate_evse_id(str(evse_id))

            url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/evdriver/unlockConnector"
            params = {"identifier": station_id,
                      "tenantId": current_app.config['TENANT_ID']}
            body = {
                "evseId": evse_id,
                "connectorId": connector_id
            }

            logger.info(f"Unlocking connector for {station_id}: {body}")
            r = requests.post(url, params=params, json=body, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Unlock connector response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Unlock connector failed: {e}")
            raise APIError(f"Unlock connector failed: {str(e)}")

    @staticmethod
    def trigger_message(station_id: str, evse_id: int, requested_message: str) -> Dict[str, Any]:
        """Trigger message."""
        try:
            station_id = validate_station_id(station_id)
            evse_id = validate_evse_id(str(evse_id))

            url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/configuration/triggerMessage"
            params = {"identifier": station_id,
                      "tenantId": current_app.config['TENANT_ID']}
            body = {
                "evseId": evse_id,
                "requestedMessage": requested_message
            }

            logger.info(f"Triggering message for {station_id}: {body}")
            r = requests.post(url, params=params, json=body, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Trigger message response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Trigger message failed: {e}")
            raise APIError(f"Trigger message failed: {str(e)}")

    @staticmethod
    def change_availability(station_id: str, evse_id: int, operational_status: str) -> Dict[str, Any]:
        """Change availability."""
        try:
            station_id = validate_station_id(station_id)
            evse_id = validate_evse_id(str(evse_id))

            url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/configuration/changeAvailability"
            params = {"identifier": station_id,
                      "tenantId": current_app.config['TENANT_ID']}
            body = {
                "evseId": evse_id,
                "operationalStatus": operational_status
            }

            logger.info(f"Changing availability for {station_id}: {body}")
            r = requests.post(url, params=params, json=body, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Change availability response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Change availability failed: {e}")
            raise APIError(f"Change availability failed: {str(e)}")

    @staticmethod
    def update_firmware(station_id: str, firmware_url: str, retries: int, retry_interval: int,
                        retrieve_datetime: str, install_datetime: str) -> Dict[str, Any]:
        """Update firmware."""
        try:
            station_id = validate_station_id(station_id)
            firmware_url = validate_url(firmware_url)

            import time
            request_id = int(time.time())

            url = f"{current_app.config['CORE_BASE_URL']}/ocpp/2.0.1/configuration/updateFirmware"
            params = {"identifier": station_id,
                      "tenantId": current_app.config['TENANT_ID']}
            body = {
                "requestId": request_id,
                "retries": retries,
                "retryInterval": retry_interval,
                "firmware": {
                    "location": firmware_url,
                    "retrieveDateTime": retrieve_datetime,
                    "installDateTime": install_datetime
                }
            }

            logger.info(f"Updating firmware for {station_id}: {body}")
            r = requests.post(url, params=params, json=body, timeout=20)
            r.raise_for_status()

            res = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {
                "status_code": r.status_code, "text": r.text
            }

            logger.info(f"Firmware update response: {res}")
            return {"success": True, "response": res}

        except Exception as e:
            logger.error(f"Firmware update failed: {e}")
            raise APIError(f"Firmware update failed: {str(e)}")

    @staticmethod
    def get_charger_status(station_id: str) -> str:
        """Get charger status."""
        try:
            station_id = validate_station_id(station_id)

            status_rows = db_query(
                """
                SELECT "connectorStatus"
                FROM "StatusNotifications"
                WHERE "stationId" = %s AND "evseId" = 1
                ORDER BY "timestamp" DESC
                LIMIT 1
                """,
                (station_id,)
            )

            if status_rows:
                return status_rows[0]["connectorStatus"]
            else:
                return "Unknown"

        except Exception as e:
            logger.error(f"Get charger status failed: {e}")
            raise DatabaseError(f"Get charger status failed: {str(e)}")

    @staticmethod
    def get_active_transactions_for_station(station_id: str) -> List[Dict[str, Any]]:
        """Get active transactions for a station (for dropdowns)."""
        try:
            station_id = validate_station_id(station_id)

            tx_rows = db_query(
                """
                SELECT "transactionId", "stationId", "createdAt", "isActive", "chargingState"
                FROM "Transactions"
                WHERE "stationId" = %s AND "isActive" = true
                ORDER BY "createdAt" DESC
                LIMIT 50
                """,
                (station_id,)
            )

            # Convert datetime objects to strings for JSON serialization
            serializable_rows = []
            for row in tx_rows:
                serializable_row = {
                    "transactionId": row["transactionId"],
                    "stationId": row["stationId"],
                    "createdAt": row["createdAt"].isoformat() if row["createdAt"] else None,
                    "isActive": row["isActive"],
                    "chargingState": row["chargingState"]
                }
                serializable_rows.append(serializable_row)

            return serializable_rows

        except Exception as e:
            logger.error(f"Get active transactions failed: {e}")
            raise DatabaseError(f"Get active transactions failed: {str(e)}")

    @staticmethod
    def get_transactions_for_station(station_id: str) -> List[Dict[str, Any]]:
        """Get recent transactions for a station (active and inactive)."""
        try:
            station_id = validate_station_id(station_id)

            tx_rows = db_query(
                """
                SELECT "transactionId", "stationId", "createdAt", "isActive", "chargingState"
                FROM "Transactions"
                WHERE "stationId" = %s
                ORDER BY "createdAt" DESC
                LIMIT 50
                """,
                (station_id,)
            )

            # Convert datetime objects to strings for JSON serialization
            serializable_rows = []
            for row in tx_rows:
                serializable_row = {
                    "transactionId": row["transactionId"],
                    "stationId": row["stationId"],
                    "createdAt": row["createdAt"].isoformat() if row["createdAt"] else None,
                    "isActive": row["isActive"],
                    "chargingState": row["chargingState"]
                }
                serializable_rows.append(serializable_row)

            return serializable_rows

        except Exception as e:
            logger.error(f"Get transactions failed: {e}")
            raise DatabaseError(f"Get transactions failed: {str(e)}")

    @staticmethod
    def get_meter_values(station_id: str) -> List[Dict[str, Any]]:
        """Get meter values for a station."""
        try:
            station_id = validate_station_id(station_id)

            meter_values = db_query(
                """
                SELECT 
                    mv."timestamp",
                    mv."transactionEventId",
                    mv."transactionDatabaseId",
                    mv."sampledValue",
                    mv."connectorId",
                    te."stationId"
                FROM "MeterValues" mv
                INNER JOIN "TransactionEvents" te ON mv."transactionEventId" = te.id
                WHERE te."stationId" = %s
                ORDER BY mv."timestamp" DESC
                LIMIT 10
                """,
                (station_id,)
            )

            return meter_values

        except Exception as e:
            logger.error(f"Get meter values failed: {e}")
            raise DatabaseError(f"Get meter values failed: {str(e)}")

    @staticmethod
    def get_composite_schedule_data(station_id: str) -> List[Dict[str, Any]]:
        """Get composite schedule data for a station."""
        try:
            station_id = validate_station_id(station_id)

            schedule_data = db_query(
                """
                SELECT 
                    "startPeriod",
                    "limit",
                    "numberOfPhases"
                FROM "CompositeSchedules"
                WHERE "stationId" = %s
                ORDER BY "startPeriod" ASC
                LIMIT 50
                """,
                (station_id,)
            )

            return schedule_data

        except Exception as e:
            logger.error(f"Get composite schedule data failed: {e}")
            raise DatabaseError(
                f"Get composite schedule data failed: {str(e)}")
