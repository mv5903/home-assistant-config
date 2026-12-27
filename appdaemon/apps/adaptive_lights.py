"""Keep lights that are on at the right white for the time of day.

Only changes color. Never turns a light on or off, and keeps its brightness.

Settings (apps.yaml):
  lights      a light group, or a list of lights (required)
  every       minutes between updates, counted from the full hour (5)
  transition  seconds each change takes to fade in (60)
  paused_by   list of entities; nothing happens while any of them is "on"
  dry_run     true = only log what would happen (false)
"""

from datetime import timedelta

from appdaemon.plugins.hass import Hass
from light_color import sun_white


class AdaptiveLights(Hass):
    def initialize(self):
        self.transition = self.args.get("transition", 60)
        self.dry_run = self.args.get("dry_run", False)
        every = self.args.get("every", 5)

        now = self.datetime()
        hour = now.replace(minute=0, second=0, microsecond=0)
        first = hour + timedelta(minutes=(now.minute // every + 1) * every)
        self.run_every(self.update, first, every * 60)
        self.log(f"Updating {self.args['lights']} every {every} min" + (" (dry run)" if self.dry_run else ""))

    def update(self, **kwargs):
        if any(self.get_state(e) == "on" for e in self.args.get("paused_by", [])):
            return
        elevation = self.get_state("sun.sun", attribute="elevation")
        if elevation is None:
            self.log("No sun elevation yet, skipping", level="WARNING")
            return

        changed = 0
        for light in self.all_lights():
            info = self.get_state(light, attribute="all") or {}
            if info.get("state") != "on":
                continue
            attributes = info["attributes"]
            data = sun_white(
                elevation,
                attributes.get("supported_color_modes") or [],
                attributes.get("effect_list") is not None,
            )
            if data is None:
                continue
            brightness = attributes.get("brightness")
            data["brightness"] = 255 if brightness is None else brightness
            data["transition"] = self.transition
            changed += 1
            if self.dry_run:
                self.log(f"DRY RUN {light}: {data}")
            else:
                self.call_service("light/turn_on", entity_id=light, **data)
        self.log(f"Sun at {elevation}: updated {changed} lights", level="DEBUG")

    def all_lights(self):
        """The configured lights, with a group replaced by its members."""
        lights = self.args["lights"]
        if isinstance(lights, str):
            lights = self.get_state(lights, attribute="entity_id") or [lights]
        return lights
