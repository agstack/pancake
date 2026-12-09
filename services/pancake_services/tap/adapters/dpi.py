"""The TAP adapters the DPI demo uses, under the name the demo calls the service.

The DPI layer service answers the same routes the connector package was written
against, so these are the same classes. Only the screen and the forecast are
offered here; the DPI serves no vegetation-index layer.
"""

from pancake_services.tap.adapters.terrapipe_os.deforestation import DeforestationAdapter
from pancake_services.tap.adapters.terrapipe_os.weather import WeatherForecastAdapter

__all__ = ["DeforestationAdapter", "WeatherForecastAdapter"]
