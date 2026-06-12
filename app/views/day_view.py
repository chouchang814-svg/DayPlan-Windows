"""日视图"""
from .base_view import BaseView


class DayView(BaseView):
    def __init__(self, parent=None):
        super().__init__("day", parent)
