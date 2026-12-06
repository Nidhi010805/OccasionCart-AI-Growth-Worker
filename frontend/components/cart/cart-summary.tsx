import type {
  AgentCart,
} from "@/lib/types/agent";

import {
  BudgetMeter,
} from "./budget-meter";


export function CartSummary({
  cart,
}: {
  cart: AgentCart;
}) {
  return (
    <BudgetMeter
      total={cart.total_paise}
      budget={cart.budget_paise}
      remaining={
        cart.remaining_paise
      }
    />
  );
}