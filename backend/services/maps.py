import os
from urllib.parse import urlencode, urlsplit

from pydantic import BaseModel, Field, field_validator


class Location(BaseModel):
    address: str = Field(default="", max_length=400)
    map_embed: str = Field(default="", max_length=4096)

    @field_validator("address", "map_embed")
    @classmethod
    def clean(cls, value):
        return value.strip()

    @field_validator("map_embed")
    @classmethod
    def shared_map(cls, value):
        if not value:
            return ""
        url = urlsplit(value)
        if (url.scheme != "https" or url.netloc != "www.google.com"
                or url.path != "/maps/embed" or not url.query.startswith("pb=!")
                or url.fragment or any(ch in value for ch in '<>"\r\n\t&')):
            raise ValueError("Expected a Google Maps embed URL")
        return value


def map_links(company):
    address = company.get("address", "")
    query = " ".join(filter(None, [company["name"], address]))
    links = {"search": "https://www.google.com/maps/search/?" +
             urlencode({"api": 1, "query": query}), "directions": "", "embed": ""}
    if address:
        links["directions"] = "https://www.google.com/maps/dir/?" + urlencode(
            {"api": 1, "destination": address})
    key = os.getenv("GOOGLE_MAPS_EMBED_KEY", "").strip()
    if company.get("map_embed"):
        links["embed"] = company["map_embed"]
    elif key:
        links["embed"] = "https://www.google.com/maps/embed/v1/search?" + urlencode(
            {"key": key, "q": query})
    return links
