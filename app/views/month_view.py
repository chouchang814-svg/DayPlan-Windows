"""月视图"""
from .base_view import BaseView


class MonthView(BaseView):
    def __init__(self, parent=None):
        super().__init__("month", parent)
