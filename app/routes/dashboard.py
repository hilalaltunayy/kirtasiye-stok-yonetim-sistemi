"""Gösterge Paneli."""
from flask import Blueprint, render_template

from ..database import get_db
from ..services import dashboard_service

bp = Blueprint("panel", __name__)


@bp.get("/")
def index():
    return render_template("dashboard.html", ozet=dashboard_service.summary(get_db()))
