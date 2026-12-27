"""Turn a light on while a room is occupied, and off once it has been empty.

One class, many rooms: add another block to apps.yaml to cover another room.

Settings (apps.yaml):
  presence      occupancy or motion binary_sensor (required)
  light         light to control (required)
  off_delay     seconds the room must stay empty before the light goes off (30)
  dim_below     if the light is already on but dimmer than this (0-255), light it
                again. Catches the dim night color still being on in the morning (10)
  sleep_mode    entity that is "on" while sleeping (optional)
  color_paused  entity that is "on" while adaptive color is paused (optional)
  paused_by     list of entities; the app does nothing while any of them is "on",
                for example Away Mode (optional)
  dry_run       true = only log what would happen (false)
"""

from appdaemon.plugins.hass import Hass


class PresenceLight(Hass):
    def initialize(self):
        self.presence = self.args["presence"]
        self.light = self.args["light"]
        self.off_delay = self.args.get("off_delay", 30)
        self.dim_below = self.args.get("dim_below", 10)
        self.dry_run = self.args.get("dry_run", False)

        self.listen_state(self.on_occupied, self.presence, new="on")
        self.listen_state(self.on_empty, self.presence, new="off", duration=self.off_delay)
        self.log(f"Watching {self.presence} for {self.light}" + (" (dry run)" if self.dry_run else ""))

    def on_occupied(self, entity, attribute, old, new, **kwargs):
        if self.is_paused():
            return
        if self.is_on("sleep_mode"):
            self.act("night color", "script/apply_adaptive_lighting",
                     target_lights={"entity_id": self.light}, override_mode="bedtime", transition=0)
        elif not self.needs_light():
            self.log("Occupied: light is already on, leaving it alone")
        elif self.is_on("color_paused"):
            self.act("light on, color unchanged", "light/turn_on", entity_id=self.light)
        else:
            self.act("daytime color", "script/apply_adaptive_lighting",
                     target_lights={"entity_id": self.light}, transition=0)

    def on_empty(self, entity, attribute, old, new, **kwargs):
        if self.is_paused():
            return
        self.act("empty, light off", "light/turn_off", entity_id=self.light)

    def is_paused(self):
        """True while any entity in paused_by is on."""
        active = [e for e in self.args.get("paused_by", []) if self.get_state(e) == "on"]
        if active:
            self.log(f"Paused by {', '.join(active)}")
        return bool(active)

    def needs_light(self):
        """True if the light is off, or on but very dim."""
        state = self.get_state(self.light)
        if state == "off":
            return True
        brightness = self.get_state(self.light, attribute="brightness")
        return state == "on" and brightness is not None and brightness < self.dim_below

    def is_on(self, setting):
        """True if the entity named by this setting is on. False if not configured."""
        entity = self.args.get(setting)
        return entity is not None and self.get_state(entity) == "on"

    def act(self, reason, service, **data):
        self.log(f"{'DRY RUN ' if self.dry_run else ''}{reason}: {service}")
        if not self.dry_run:
            self.call_service(service, **data)
