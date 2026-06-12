"""周视图"""
from .base_view import BaseView


class WeekView(BaseView):
    def __init__(self, parent=None):
        super().__init__("week", parent)
