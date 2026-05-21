# utils/insights.py
import os
from typing import List, Dict

class HybridInsights:
    def __init__(self):
        self.use_ai = bool(os.getenv("ANTHROPIC_API_KEY"))
        if self.use_ai:
            try:
                import anthropic
                self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
            except ImportError:
                self.use_ai = False
                print("Anthropic not installed, using rule-based insights")
    
    def get_insights(self, df_workouts, df_running, df_sleep, df_nutrition):
        if self.use_ai:
            return self._ai_insights(df_workouts, df_running, df_sleep, df_nutrition)
        else:
            return self._rule_based_insights(df_workouts, df_running, df_sleep, df_nutrition)
    
    def _rule_based_insights(self, *args, **kwargs):
        """Ваши существующие rule-based инсайты"""
        insights = []
        
        # Копируем логику из вашего overview.py и running.py
        # ...
        
        return insights
