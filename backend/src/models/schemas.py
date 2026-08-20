"""
Pydantic schemas and interface contracts for Catalog Agent & Versus Comparison Engine.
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

class VersusScoreBreakdown(BaseModel):
    """Component scores contributing to the overall Versus points meter."""
    display_score: float = 0.0
    performance_score: float = 0.0
    cameras_score: float = 0.0
    operating_system_score: float = 0.0
    design_score: float = 0.0
    connectivity_score: float = 0.0
    battery_score: float = 0.0
    value_score: float = 0.0
    total_score: int = 0

class VersusProductCard(BaseModel):
    """Enriched product entity for the Versus head-to-head comparison card."""
    sku: str = Field(description="Unique product SKU")
    name: str = Field(description="Full product title")
    brand: str = Field(description="Manufacturer brand")
    category: str = Field(description="Product category")
    price: float = Field(description="Current retail price in USD")
    original_price: Optional[float] = Field(default=None, description="MSRP price")
    rating: Optional[float] = Field(default=None, description="Customer rating")
    review_count: Optional[int] = Field(default=None, description="Review count")
    image_url: Optional[str] = Field(default=None, description="Product image or icon URL")
    versus_score: int = Field(default=75, ge=0, le=100, description="Overall Versus score points (0-100)")
    score_breakdown: Optional[VersusScoreBreakdown] = None
    is_winner: bool = Field(default=False, description="Whether this product won the head-to-head comparison")
    winner_badge: Optional[str] = Field(default=None, description="Badge text (e.g. 'WINNER', 'TOP PERFORMANCE', 'BEST VALUE')")
    reasons_to_choose: List[str] = Field(default_factory=list, description="List of explicit advantage bullet points over the other product")
    short_description: Optional[str] = None
    specifications: Dict[str, Any] = Field(default_factory=dict)

class ComparativeSpecItem(BaseModel):
    """Single row in the comparative specifications accordion."""
    name: str = Field(description="Display label of the specification (e.g. Display Size, Processor, RAM)")
    val_a: str = Field(description="Formatted value for Product A")
    val_b: str = Field(description="Formatted value for Product B")
    num_a: Optional[float] = Field(default=None, description="Normalized numeric value for Product A (for visual bar)")
    num_b: Optional[float] = Field(default=None, description="Normalized numeric value for Product B (for visual bar)")
    unit: Optional[str] = Field(default=None, description="Unit of measurement (e.g. GHz, GB, mAh, g, \")")
    higher_is_better: bool = Field(default=True, description="Whether higher numeric value represents superior hardware")
    winner: str = Field(default="tie", description="'a', 'b', or 'tie'")
    is_different: bool = Field(default=True, description="Whether values differ between Product A and Product B")

class SpecCategoryGroup(BaseModel):
    """Group of specifications under a single accordion category."""
    category_name: str = Field(description="Category header (e.g. Design, Display, Performance)")
    icon: str = Field(default="fa-solid fa-microchip", description="FontAwesome icon class")
    winner_name: Optional[str] = Field(default=None, description="Name of winning product for this chapter (or EVEN)")
    winner_side: str = Field(default="tie", description="'a', 'b', or 'tie'")
    specs: List[ComparativeSpecItem] = Field(default_factory=list)

class VersusVerdict(BaseModel):
    """AI-synthesized executive summary and persona buying recommendations."""
    executive_summary: str = Field(description="High-level narrative comparing the two devices")
    recommendation_a: str = Field(description="Ideal buyer persona / use case for Product A")
    recommendation_b: str = Field(description="Ideal buyer persona / use case for Product B")
    value_verdict: Optional[str] = Field(default=None, description="Price-to-performance analysis")

class SuggestionItem(BaseModel):
    """Autocomplete search suggestion item."""
    sku: str
    name: str
    clean_name: Optional[str] = None
    brand: str
    category: str
    price: float
    rating: Optional[float] = 0.0
    reviewCount: Optional[int] = 0
    image_url: Optional[str] = None
    snippet: Optional[str] = None


class ComparisonMatrixRow(BaseModel):
    """A row in the comparison matrix."""
    attribute_name: str = Field(description="Name of the compared attribute (e.g. Price, RAM, Battery)")
    values: Dict[str, str] = Field(description="Mapping of product SKU/name to attribute value")

class ChatRequest(BaseModel):
    """Incoming user chat or comparison query."""
    query: Optional[str] = Field(
        default="",
        min_length=0,
        max_length=1000,
        json_schema_extra={"example": "Compare Apple iPad Pro 11 vs Samsung Galaxy Tab S9"}
    )
    product_a: Optional[str] = Field(
        default=None,
        description="First product name/SKU/search term"
    )
    product_b: Optional[str] = Field(
        default=None,
        description="Second product name/SKU/search term"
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

class ForkAdvantage(BaseModel):
    """Specific winning advantage item for THE FORK comparison cards."""
    title: str = Field(description="Headline metric or feature name (e.g. 'RAM speed', 'Has branded damage-resistant glass')")
    val_formatted: str = Field(description="Formatted value with units (e.g. '6,400 MHz')")
    delta_badge: Optional[str] = Field(default=None, description="Mint green delta pill text (e.g. '+1600 MHz', '+1.5x', '+27.6 GB/s')")
    vs_baseline: Optional[str] = Field(default=None, description="Subtext comparing against baseline (e.g. 'vs 4,800 MHz')")
    chip_badge: Optional[str] = Field(default=None, description="Optional chipset/sub-attribute annotation (e.g. 'Apple A16 Bionic')")
    is_boolean: bool = Field(default=False, description="True if feature is a checkmark bullet rather than a numeric metric")

class RadarPoint(BaseModel):
    """Single axis score for the 6-dimensional AT A GLANCE spider/radar chart."""
    axis: str = Field(description="Axis name: Display, Performance, Cameras, Design, Connectivity & Features, Battery")
    score_a: float = Field(default=50.0, ge=0.0, le=100.0, description="Product A score on this axis (0-100)")
    score_b: float = Field(default=50.0, ge=0.0, le=100.0, description="Product B score on this axis (0-100)")

class ReceiptFact(BaseModel):
    """Fact row inside an interactive proof receipt breakdown."""
    label: str
    val_a: str
    val_b: str
    winner: str = "tie"  # 'a', 'b', or 'tie'
    is_boolean: bool = False

class RulingChip(BaseModel):
    """Category win token with count superscript for THE RULING sentence."""
    name: str
    count: int
    winner_side: str = "a"

class RulingPayload(BaseModel):
    """Interactive structured data for THE RULING verdict statement."""
    winner_name: str
    winner_side: str
    winning_chips: List[RulingChip] = Field(default_factory=list)
    losing_chips: List[RulingChip] = Field(default_factory=list)
    formatted_html: str
    receipts: Dict[str, List[ReceiptFact]] = Field(default_factory=dict)


class TableDiffRow(BaseModel):
    """A row in the clean 1-to-1 differences table matching Screenshot 3."""
    metric: str
    val_a: str
    val_b: str
    is_boolean: bool = False
    winner_target: str = "EVEN"
    winner_type: str = "tie"  # 'a', 'b', or 'tie'
    is_different: bool = True

class ChatResponse(BaseModel):
    """Agent response with formatted comparison matrix, structured 1-1 Matchup data, and grounding metadata."""
    query: str
    response_markdown: str
    products_compared: List[str] = Field(default_factory=list)
    citations: List[CitationSource] = Field(default_factory=list)
    execution_time_ms: float = 0.0
    model: str = "gemini-3.5-flash"
    cached: bool = False
    brand_name: str = "MATCHUP"

    # Core comparison entities
    product_a: Optional[VersusProductCard] = None
    product_b: Optional[VersusProductCard] = None
    overall_winner: Optional[str] = None
    winner_badge: Optional[str] = None

    # 1-to-1 Versus Screen-Match Extensions
    ruling: Optional[RulingPayload] = None
    radar_chart: List[RadarPoint] = Field(default_factory=list)
    fork_a: List[ForkAdvantage] = Field(default_factory=list)
    fork_b: List[ForkAdvantage] = Field(default_factory=list)
    table_diffs: List[TableDiffRow] = Field(default_factory=list)

    # Legacy & categorized accordion compatibility
    spec_categories: List[SpecCategoryGroup] = Field(default_factory=list)
    verdict: Optional[VersusVerdict] = None
