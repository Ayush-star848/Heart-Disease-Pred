"""
backend/routes/predict.py
==========================
POST /api/predict        — run ensemble prediction
POST /api/save-summary   — store summary server-side, return token URL
"""
from flask import Blueprint, request, jsonify
from backend.models.predictor import predictor
from backend.utils.validators import validate_inputs
from backend.utils.recommendations import build_recommendations, build_detail_summary
from backend.routes.pages import save_summary

predict_bp = Blueprint("predict", __name__)


@predict_bp.route("/api/predict", methods=["POST"])
def predict():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"success": False, "error": "Invalid JSON body"}), 400

    v = validate_inputs(payload)
    if not v.is_valid:
        return jsonify({"success": False, "errors": v.errors}), 422

    try:
        sel    = v.cleaned.pop("selected_models", None)
        result = predictor.predict_ensemble(inputs=v.cleaned, selected_models=sel)
    except FileNotFoundError as e:
        return jsonify({"success": False, "error": str(e)}), 503
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

    recs    = build_recommendations(v.cleaned, result["risk_tier"])
    summary = build_detail_summary(v.cleaned, result)

    return jsonify({
        "success":         True,
        "model_results":   result["model_results"],
        "ensemble_prob":   result["ensemble_prob"],
        "ensemble_pred":   result["ensemble_pred"],
        "risk_tier":       result["risk_tier"],
        "positive_count":  result["positive_count"],
        "total_models":    result["total_models"],
        "best_model":      result["best_model"],
        "recommendations": recs,
        "summary":         summary,
    }), 200


@predict_bp.route("/api/save-summary", methods=["POST"])
def save_summary_route():
    """
    Receives the full summary dict from the browser.
    Stores it server-side (in-memory) keyed by UUID.
    Returns a short redirect URL: /summary?token=<uuid>
    No large data ever goes into a URL query string or cookie.
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"success": False, "error": "No data received"}), 400

    token    = save_summary(data)
    redirect = f"/summary?token={token}"

    return jsonify({"success": True, "redirect": redirect}), 200
