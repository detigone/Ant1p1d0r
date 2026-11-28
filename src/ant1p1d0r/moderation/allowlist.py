from dataclasses import dataclass, field


@dataclass(slots=True)
class GuildLists:
    ignored_channels: set[int] = field(default_factory=set)
    trusted_roles: set[int] = field(default_factory=set)
    blocked_domains: set[str] = field(default_factory=set)

    def should_ignore(self, channel_id: int, role_ids: set[int]) -> bool:
        return channel_id in self.ignored_channels or bool(self.trusted_roles & role_ids)
