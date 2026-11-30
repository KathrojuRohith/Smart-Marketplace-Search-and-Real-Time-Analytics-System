from flask import Blueprint, jsonify, request

from services.analytics_service import analytics_summary

analytics = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@analytics.get("")
def summary():
    try:
        window = int(request.args.get("window_minutes", "60"))
        return jsonify(analytics_summary(window))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
