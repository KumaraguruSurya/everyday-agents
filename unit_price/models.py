"""The shape of one offer. The AI must fill in exactly these fields."""

from pydantic import BaseModel, Field


class Offer(BaseModel):
    name: str = Field(description="Product name, e.g. 'Milo 1.5kg tin'")
    size: float = Field(description="Size of ONE pack, e.g. 500 for a 500 g pack")
    unit: str = Field(description="Unit of the size: g, kg, ml, l or pcs")
    packs: int = Field(1, description="How many packs you get for the price: 3 for '3 for $5', 2 for 'buy 1 get 1 free'")
    price: float = Field(description="Total price in dollars for all those packs together")


class OfferList(BaseModel):
    offers: list[Offer]
