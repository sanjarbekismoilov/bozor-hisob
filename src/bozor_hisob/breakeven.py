"""Spoilage-adjusted dynamic break-even and daily produce ledger engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class BreakEvenSnapshot:
    step: int
    remaining_qty_kg: float
    naive_remaining_qty_kg: float
    total_cost_uzs: float
    revenue_uzs: float
    net_profit_uzs: float
    deficit_uzs: float
    spoilage_qty_kg: float
    spoilage_share_pct: float
    spoilage_loss_uzs: float
    min_breakeven_price_uzs: Optional[float]
    naive_breakeven_price_uzs: Optional[float]
    price_gap_uzs: Optional[float]
    status: str  # profitable | safe | warning_above_ceiling
    exceeds_market_ceiling: bool
    underpricing_risk_adjusted: bool
    underpricing_risk_naive: bool


@dataclass
class BatchState:
    product_id: str
    initial_qty_kg: float
    purchase_price_uzs: float
    market_ceiling_uzs: float
    restocked_qty_kg: float = 0.0
    restocked_cost_uzs: float = 0.0
    sold_qty_kg: float = 0.0
    revenue_uzs: float = 0.0
    spoiled_qty_kg: float = 0.0
    history: List[Dict] = field(default_factory=list)

    @property
    def total_stocked_kg(self) -> float:
        return round(self.initial_qty_kg + self.restocked_qty_kg, 4)

    @property
    def total_cost_uzs(self) -> float:
        return round(self.initial_qty_kg * self.purchase_price_uzs + self.restocked_cost_uzs, 2)

    @property
    def avg_purchase_cost_uzs(self) -> float:
        if self.total_stocked_kg <= 0:
            return 0.0
        return self.total_cost_uzs / self.total_stocked_kg

    @property
    def remaining_qty_kg(self) -> float:
        """Usable stock left on the stall after both sales and spoiled produce."""
        return round(max(0.0, self.total_stocked_kg - self.sold_qty_kg - self.spoiled_qty_kg), 4)

    @property
    def naive_remaining_qty_kg(self) -> float:
        """Stock left if spoilage is ignored (used as baseline comparison in H2)."""
        return round(max(0.0, self.total_stocked_kg - self.sold_qty_kg), 4)

    @property
    def net_profit_uzs(self) -> float:
        return round(self.revenue_uzs - self.total_cost_uzs, 2)

    @property
    def deficit_uzs(self) -> float:
        return round(max(0.0, self.total_cost_uzs - self.revenue_uzs), 2)

    @property
    def spoilage_loss_uzs(self) -> float:
        return round(self.spoiled_qty_kg * self.avg_purchase_cost_uzs, 2)

    def min_breakeven_price_per_kg(self) -> Optional[float]:
        """Minimum required price per remaining kg to recover morning + restock cost."""
        if self.deficit_uzs <= 0:
            return 0.0
        if self.remaining_qty_kg <= 0:
            return None  # Unrecoverable deficit: zero usable stock left
        return round(self.deficit_uzs / self.remaining_qty_kg, 2)

    def naive_breakeven_price_per_kg(self) -> Optional[float]:
        """Naive break-even price ignoring logged spoilage."""
        if self.deficit_uzs <= 0:
            return 0.0
        if self.naive_remaining_qty_kg <= 0:
            return None
        return round(self.deficit_uzs / self.naive_remaining_qty_kg, 2)

    def apply_event(self, action: str, qty_kg: float, amount_uzs: float = 0.0) -> None:
        """Apply one confirmed sale, spoilage write-off, or mid-day restock event.

        Raises ValueError if a sale or spoilage quantity exceeds usable remaining stock,
        preventing negative inventory balances in the daily ledger.
        """
        if qty_kg <= 0:
            raise ValueError("qty_kg must be positive")
        if action == "sale":
            if qty_kg > self.remaining_qty_kg + 1e-6:
                raise ValueError(
                    f"Sale qty {qty_kg} kg exceeds remaining stock {self.remaining_qty_kg} kg"
                )
            self.sold_qty_kg = round(self.sold_qty_kg + qty_kg, 4)
            self.revenue_uzs = round(self.revenue_uzs + amount_uzs, 2)
        elif action == "spoilage":
            if qty_kg > self.remaining_qty_kg + 1e-6:
                raise ValueError(
                    f"Spoilage qty {qty_kg} kg exceeds remaining stock {self.remaining_qty_kg} kg"
                )
            self.spoiled_qty_kg = round(self.spoiled_qty_kg + qty_kg, 4)
        elif action == "restock":
            self.restocked_qty_kg = round(self.restocked_qty_kg + qty_kg, 4)
            self.restocked_cost_uzs = round(self.restocked_cost_uzs + amount_uzs, 2)
        else:
            raise ValueError(f"Unsupported action: {action}")

        self.history.append({"action": action, "qty_kg": qty_kg, "amount_uzs": amount_uzs})

    def snapshot(self, step: int, clearance_offer_uzs_per_kg: Optional[float] = None) -> BreakEvenSnapshot:
        adj_price = self.min_breakeven_price_per_kg()
        naive_price = self.naive_breakeven_price_per_kg()

        if self.deficit_uzs <= 0:
            status = "profitable"
            exceeds_ceiling = False
        elif adj_price is None or adj_price > self.market_ceiling_uzs:
            status = "warning_above_ceiling"
            exceeds_ceiling = True
        else:
            status = "safe"
            exceeds_ceiling = False

        price_gap: Optional[float] = None
        if adj_price is not None and naive_price is not None:
            price_gap = round(adj_price - naive_price, 2)

        risk_adj = False
        risk_naive = False
        if clearance_offer_uzs_per_kg is not None and self.deficit_uzs > 0:
            risk_adj = adj_price is None or adj_price > clearance_offer_uzs_per_kg
            risk_naive = naive_price is None or naive_price > clearance_offer_uzs_per_kg

        spoilage_share = (
            round((self.spoiled_qty_kg / self.total_stocked_kg) * 100.0, 2)
            if self.total_stocked_kg > 0
            else 0.0
        )

        return BreakEvenSnapshot(
            step=step,
            remaining_qty_kg=self.remaining_qty_kg,
            naive_remaining_qty_kg=self.naive_remaining_qty_kg,
            total_cost_uzs=self.total_cost_uzs,
            revenue_uzs=self.revenue_uzs,
            net_profit_uzs=self.net_profit_uzs,
            deficit_uzs=self.deficit_uzs,
            spoilage_qty_kg=self.spoiled_qty_kg,
            spoilage_share_pct=spoilage_share,
            spoilage_loss_uzs=self.spoilage_loss_uzs,
            min_breakeven_price_uzs=adj_price,
            naive_breakeven_price_uzs=naive_price,
            price_gap_uzs=price_gap,
            status=status,
            exceeds_market_ceiling=exceeds_ceiling,
            underpricing_risk_adjusted=risk_adj,
            underpricing_risk_naive=risk_naive,
        )


def spoilage_switch_point_pct(purchase_price_uzs: float, market_ceiling_uzs: float) -> float:
    """Exact morning spoilage percentage s* where break-even price equals market ceiling.

    Formula: s* = (1 - P_buy / P_ceiling) * 100
    """
    if market_ceiling_uzs <= 0:
        raise ValueError("market_ceiling_uzs must be positive")
    if purchase_price_uzs >= market_ceiling_uzs:
        return 0.0
    return round((1.0 - (purchase_price_uzs / market_ceiling_uzs)) * 100.0, 2)


def evaluate_trading_scenario(scenario: dict) -> dict:
    """Replay a full trading-day scenario and compare adjusted vs. naive break-even alerts."""
    batch = BatchState(
        product_id=scenario["product_id"],
        initial_qty_kg=float(scenario["initial_qty_kg"]),
        purchase_price_uzs=float(scenario["purchase_price_uzs"]),
        market_ceiling_uzs=float(scenario["market_ceiling_uzs"]),
    )
    offer = float(scenario["clearance_offer_uzs_per_kg"])
    snapshots: List[BreakEvenSnapshot] = []

    first_risk_step_adj: Optional[int] = None
    first_risk_step_naive: Optional[int] = None
    first_ceiling_breach_adj: Optional[int] = None
    first_ceiling_breach_naive: Optional[int] = None

    for ev in scenario["events"]:
        batch.apply_event(
            action=ev["action"],
            qty_kg=float(ev["qty_kg"]),
            amount_uzs=float(ev.get("amount_uzs", 0.0)),
        )
        snap = batch.snapshot(step=int(ev["step"]), clearance_offer_uzs_per_kg=offer)
        snapshots.append(snap)

        if snap.underpricing_risk_adjusted and first_risk_step_adj is None:
            first_risk_step_adj = snap.step
        if snap.underpricing_risk_naive and first_risk_step_naive is None:
            first_risk_step_naive = snap.step
        if snap.exceeds_market_ceiling and first_ceiling_breach_adj is None:
            first_ceiling_breach_adj = snap.step
        if (
            snap.deficit_uzs > 0
            and (snap.naive_breakeven_price_uzs is None or snap.naive_breakeven_price_uzs > batch.market_ceiling_uzs)
            and first_ceiling_breach_naive is None
        ):
            first_ceiling_breach_naive = snap.step

    final = snapshots[-1]
    lead_steps: Optional[int] = None
    if first_risk_step_adj is not None:
        if first_risk_step_naive is None:
            lead_steps = len(snapshots) - first_risk_step_adj + 1
        else:
            lead_steps = first_risk_step_naive - first_risk_step_adj

    return {
        "scenario_id": scenario["scenario_id"],
        "product_id": scenario["product_id"],
        "label": scenario["label"],
        "theoretical_switch_point_pct": spoilage_switch_point_pct(
            batch.purchase_price_uzs, batch.market_ceiling_uzs
        ),
        "final_spoilage_pct": final.spoilage_share_pct,
        "final_remaining_kg": final.remaining_qty_kg,
        "final_deficit_uzs": final.deficit_uzs,
        "final_net_profit_uzs": final.net_profit_uzs,
        "final_min_breakeven_uzs": final.min_breakeven_price_uzs,
        "final_naive_breakeven_uzs": final.naive_breakeven_price_uzs,
        "final_price_gap_uzs": final.price_gap_uzs,
        "clearance_offer_uzs": offer,
        "final_status": final.status,
        "underpricing_flagged_adjusted": final.underpricing_risk_adjusted,
        "underpricing_flagged_naive": final.underpricing_risk_naive,
        "first_risk_step_adjusted": first_risk_step_adj,
        "first_risk_step_naive": first_risk_step_naive,
        "early_warning_lead_steps": lead_steps,
        "ceiling_breached_adjusted": first_ceiling_breach_adj is not None,
        "ceiling_breached_naive": first_ceiling_breach_naive is not None,
        "snapshots": snapshots,
    }
