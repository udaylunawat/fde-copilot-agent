"""
Pydantic schemas and interface contracts for Catalog Agent.
Enforces contract-first design, type safety, and structured output.
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class CatalogQueryInput(BaseModel):
    """Input parameters for the query_catalog tool."""
    products: List[str] = Field(
        ...,
        min_length=1,
        description="List of product names, brands, or keywords to search (e.g. ['iPad Pro', 'Galaxy Tab S9'])"
    )
    attributes: Optional[List[str]] = Field(
        default=None,
        description="Specific attributes to compare (e.g. ['price', 'processor', 'ram', 'display', 'battery_life'])"
    )
    category: Optional[str] = Field(
        default=None,
        description="Optional category filter (e.g. 'Tablets', 'Laptops', 'Smartphones', 'Headphones')"
    )
    max_results: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Maximum number of matching products to return"
    )
    include_descriptions: bool = Field(
        default=False,
        description="Flag to prune long text descriptions during reasoning turns to save token budget"
    )

class ProductSpecification(BaseModel):
    """Normalized product specifications."""
    display: Optional[str] = None
    processor: Optional[str] = None
    ram: Optional[str] = None
    storage: Optional[str] = None
    gpu: Optional[str] = None
    battery_life: Optional[str] = None
    operating_system: Optional[str] = None
    weight: Optional[str] = None
    ports: Optional[str] = None
    camera: Optional[str] = None
    noise_cancellation: Optional[str] = None
    extra_specs: Dict[str, Any] = Field(default_factory=dict)

class ProductItem(BaseModel):
    """Structured representation of a catalog product."""
    sku: str = Field(description="Unique product SKU")
    name: str = Field(description="Full product title")
    brand: str = Field(description="Manufacturer brand")
    category: str = Field(description="Product category")
    price: float = Field(description="Current retail price in USD")
    original_price: Optional[float] = Field(default=None, description="MSRP price")
    rating: Optional[float] = Field(default=None, description="Customer rating")
    review_count: Optional[int] = Field(default=None, description="Review count")
    short_description: Optional[str] = Field(default=None, description="Summary")
    specifications: Dict[str, Any] = Field(default_factory=dict, description="Raw specifications JSON")

class ComparisonMatrixRow(BaseModel):
    """A row in the comparison matrix."""
    attribute_name: str = Field(description="Name of the compared attribute (e.g. Price, RAM, Battery)")
    values: Dict[str, str] = Field(description="Mapping of product SKU/name to attribute value")

class ChatRequest(BaseModel):
    """Incoming user chat query."""
    query: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        json_schema_extra={"example": "Compare the key specs and price differences between iPad Pro 11 and Samsung Galaxy Tab S9"}
    )
    session_id: Optional[str] = Field(
        default="default-session",
        description="Conversation session identifier"
    )

class FeedbackRequest(BaseModel):
    """Incoming user feedback for Human-in-the-Loop quality tracking."""
    session_id: str = Field(..., description="Session ID associated with the query")
    query: str = Field(..., min_length=3, description="Original user query")
    rating: int = Field(..., ge=-1, le=1, description="1 for thumbs up, -1 for thumbs down")
    comment: Optional[str] = Field(default=None, max_length=500, description="Optional user feedback comment")

class FeedbackResponse(BaseModel):
    """Feedback submission confirmation."""
    status: str = "success"
    message: str = "Feedback recorded successfully"
    feedback_id: str

class CitationSource(BaseModel):
    """Grounding citation pointer to catalog record."""
    sku: str
    product_name: str
    price: float

class ChatResponse(BaseModel):
    """Agent response with formatted comparison matrix and grounding metadata."""
    query: str
    response_markdown: str
    products_compared: List[str]
    citations: List[CitationSource]
    execution_time_ms: float
    model: str
