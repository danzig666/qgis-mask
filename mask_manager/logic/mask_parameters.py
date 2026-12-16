"""Options of a single mask, and their (de)serialization."""

import base64
import copy
import json

from qgis.core import QgsGeometry, QgsSettings

DEFAULTS_KEY = "mask/defaults"


class MaskParameters:
    SERIAL_VERSION = 3

    # plain JSON compatible options, with their default value
    OPTIONS = {
        "do_buffer": False,
        "buffer_units": 1.0,
        "buffer_segments": 5,
        "do_simplify": True,
        "simplify_tolerance": 1.0,
        "do_save_as": False,
        "file_path": None,
        "file_format": None,
        "polygon_mask_method": 2,
        "line_mask_method": 0,
        "do_atlas_interaction": True,
    }

    def __init__(self):
        for key, value in self.OPTIONS.items():
            setattr(self, key, value)
        # symbology (QML string). Only used by the stored defaults: the style of
        # an existing mask belongs to its layer.
        self.style = None
        # source polygons, in the CRS of the mask layer, before union and buffer
        self.orig_geometry = []

    def copy(self):
        other = copy.copy(self)
        other.orig_geometry = list(self.orig_geometry)
        return other

    @staticmethod
    def _geom_to_b64(geom):
        return base64.b64encode(bytes(geom.asWkb())).decode("ascii")

    @staticmethod
    def _geom_from_b64(data):
        geom = QgsGeometry()
        geom.fromWkb(base64.b64decode(data))
        return geom

    def to_dict(self):
        payload = {key: getattr(self, key) for key in self.OPTIONS}
        payload["version"] = self.SERIAL_VERSION
        payload["orig_geometry"] = [self._geom_to_b64(g) for g in self.orig_geometry]
        return payload

    @classmethod
    def from_dict(cls, payload):
        """Also reads the payload of the versions 1.13.x"""
        if not isinstance(payload, dict) or payload.get("version") is None:
            raise ValueError("Incompatible parameters")

        params = cls()
        for key, default in cls.OPTIONS.items():
            value = payload.get(key, default)
            if isinstance(default, (bool, int, float)) and value is not None:
                value = type(default)(value)
            setattr(params, key, default if value is None else value)
        params.style = payload.get("style")
        params.orig_geometry = [
            cls._geom_from_b64(g) for g in payload.get("orig_geometry") or [] if g
        ]
        return params

    def same_storage(self, other):
        """Whether both parameters store the mask layer at the same place"""
        if not self.do_save_as or not other.do_save_as:
            return self.do_save_as == other.do_save_as
        return self.file_path == other.file_path

    # -- user defaults

    @classmethod
    def user_defaults(cls):
        """Defaults saved by the user, or the built-in ones"""
        try:
            value = QgsSettings().value(DEFAULTS_KEY, None)
            if value and value != "@Invalid()":
                if not isinstance(value, str):
                    value = bytes(value).decode("utf-8")
                params = cls.from_dict(json.loads(value))
                # an area or a file name can never be shared between masks
                params.orig_geometry = []
                params.do_save_as = False
                params.file_path = None
                return params
        except Exception:
            pass  # unreadable (pickled by an old version, for instance)
        return cls()

    def save_as_user_defaults(self, style):
        payload = self.to_dict()
        payload.update(orig_geometry=[], do_save_as=False, file_path=None, style=style)
        QgsSettings().setValue(DEFAULTS_KEY, json.dumps(payload))

    @staticmethod
    def clear_user_defaults():
        QgsSettings().remove(DEFAULTS_KEY)
