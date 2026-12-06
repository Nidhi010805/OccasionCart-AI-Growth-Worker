export interface Product {
  product_id: string;
  sku: string;
  name: string;
  category: string;

  price_paise: number;
  quantity: number;

  primary_color?: string | null;
  image_url?: string | null;

  reason?: string;
}