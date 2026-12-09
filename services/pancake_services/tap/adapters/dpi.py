"""The TAP adapters the DPI demo uses, under the name the demo calls the service.

The DPI layer service answers the same routes the connector package was written
against, so these reuse its classes. Only the screen and the forecast are
offered here; the DPI serves no vegetation-index layer. The service tag is
"dpi", because the BITE's tags are printed in the demo's output.
"""

from pancake_services.tap.adapters.terrapipe_os import deforestation, weather


def _as_dpi(tags: list) -> list:
    return ["dpi" if tag == "terrapipe-os" else tag for tag in tags]


class DeforestationAdapter(deforestation.DeforestationAdapter):
    def bite_tags(self) -> list:
        return _as_dpi(super().bite_tags())


class WeatherForecastAdapter(weather.WeatherForecastAdapter):
    def bite_tags(self) -> list:
        return _as_dpi(super().bite_tags())


__all__ = ["DeforestationAdapter", "WeatherForecastAdapter"]
