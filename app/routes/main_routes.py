"""
Main routes for the OCPP dashboard.
"""
from flask import Blueprint, render_template, request, current_app
from app.auth import login_required
from app.database import get_db_connection
from app.services.ocpp_service import OCPPService
import logging

logger = logging.getLogger(__name__)

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
@login_required
def index():
    """Main dashboard route."""
    tab_param = request.args.get('tab', 'remote')
    error_msg = request.args.get('error')
    success_msg = request.args.get('success')

    try:
        # Get station IDs
        station_ids = OCPPService.get_station_ids(None)

        # Get ID token list
        id_token_list = OCPPService.get_id_token_list(None)

        # Get transaction list
        transaction_list = OCPPService.get_transaction_list(None)

        # Get station rows
        station_rows = OCPPService.get_station_rows(None)

        # Get auth rows
        auth_rows = OCPPService.get_auth_rows(None)

        # Get transaction rows
        tx_rows = OCPPService.get_tx_rows(None)

        # Get reservation rows
        reservation_rows = OCPPService.get_reservation_rows(None)

        return render_template('dashboard.html',
                               tab_param=tab_param,
                               error_msg=error_msg,
                               success_msg=success_msg,
                               station_ids=station_ids,
                               id_token_list=id_token_list,
                               transaction_list=transaction_list,
                               station_rows=station_rows,
                               auth_rows=auth_rows,
                               tx_rows=tx_rows,
                               reservation_rows=reservation_rows,
                               core_url=current_app.config.get(
                                   'CORE_BASE_URL', 'N/A'),
                               tenant_id=current_app.config.get(
                                   'TENANT_ID', 'N/A'),
                               db_host=current_app.config.get(
                                   'DB_HOST', 'N/A'),
                               db_port=current_app.config.get(
                                   'DB_PORT', 'N/A'),
                               db_name=current_app.config.get('DB_NAME', 'N/A'))

    except Exception as e:
        logger.error(f"Error loading dashboard: {e}")
        # Return empty data on error
        return render_template('dashboard.html',
                               tab_param=tab_param,
                               error_msg=error_msg,
                               success_msg=success_msg,
                               station_ids=[],
                               id_token_list=[],
                               transaction_list=[],
                               station_rows=[],
                               auth_rows=[],
                               tx_rows=[],
                               reservation_rows=[],
                               core_url=current_app.config.get(
                                   'CORE_BASE_URL', 'N/A'),
                               tenant_id=current_app.config.get(
                                   'TENANT_ID', 'N/A'),
                               db_host=current_app.config.get(
                                   'DB_HOST', 'N/A'),
                               db_port=current_app.config.get(
                                   'DB_PORT', 'N/A'),
                               db_name=current_app.config.get('DB_NAME', 'N/A'))
