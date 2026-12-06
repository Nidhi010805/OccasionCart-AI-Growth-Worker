export function paiseToRupees(
  paise: number
): number {
  return paise / 100;
}

export function formatINR(
  paise: number
): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(paise / 100);
}