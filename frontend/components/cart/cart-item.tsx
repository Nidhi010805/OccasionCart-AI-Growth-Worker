import {
  Tag,
} from "lucide-react";

import {
  ProductImage,
} from "@/components/products/product-image";

import {
  formatINR,
} from "@/lib/utils/currency";

import type {
  AgentCartItem,
} from "@/lib/types/agent";


export function CartItem({
  item,
}: {
  item: AgentCartItem;
}) {
  return (
    <article className="cart-product-item">
      <div className="cart-product-image-wrap">
        <ProductImage
          imageUrl={
            item.image_url
          }
          name={item.name}
          category={
            item.category
          }
          size="lg"
        />
      </div>

      <div className="cart-product-info">
        <div className="cart-product-top">
          <span className="cart-product-category">
            {item.category}
          </span>

          <span className="cart-product-sku">
            {item.sku}
          </span>
        </div>

        <h3>
          {item.name}
        </h3>

        <div className="cart-product-meta">
          {item.primary_color && (
            <span>
              <Tag size={10} />
              {item.primary_color}
            </span>
          )}

          {item.quantity > 1 && (
            <span>
              Qty {item.quantity}
            </span>
          )}
        </div>
      </div>

      <div className="cart-product-price">
        <span>
          ITEM TOTAL
        </span>

        <strong>
          {formatINR(
            item.line_total_paise
          )}
        </strong>
      </div>

      <style jsx>{`
        .cart-product-item {
          display: grid;

          grid-template-columns:
            110px
            minmax(0, 1fr)
            auto;

          gap: 17px;

          align-items: center;

          padding: 16px;

          border:
            1px solid
            #eadbd8;

          border-radius:
            16px;

          background:
            #fffdfb;

          transition:
            transform 160ms ease,
            box-shadow 160ms ease,
            border-color 160ms ease;
        }

        .cart-product-item:hover {
          transform:
            translateY(-2px);

          border-color:
            #d8bdc3;

          box-shadow:
            0 13px 32px
            rgba(
              67,
              29,
              40,
              0.07
            );
        }

        .cart-product-image-wrap {
          width: 110px;
          height: 110px;

          overflow: hidden;

          border-radius:
            14px;
        }

        .cart-product-info {
          min-width: 0;
        }

        .cart-product-top {
          display: flex;

          align-items: center;

          justify-content:
            space-between;

          gap: 12px;
        }

        .cart-product-category {
          color:
            var(--brand);

          font-size: 9px;
          font-weight: 800;

          letter-spacing:
            0.1em;
        }

        .cart-product-sku {
          color:
            var(--muted);

          font-size: 9px;
        }

        .cart-product-info h3 {
          margin:
            5px 0 8px;

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          font-size: 21px;
          font-weight: 500;

          line-height: 1.25;

          color:
            #43111f;
        }

        .cart-product-meta {
          display: flex;

          flex-wrap: wrap;

          gap: 6px;
        }

        .cart-product-meta span {
          display: inline-flex;

          align-items: center;

          gap: 4px;

          padding:
            5px 7px;

          border:
            1px solid
            #eadbd8;

          border-radius:
            999px;

          background:
            #faf5f2;

          color:
            #775b62;

          font-size: 9px;

          text-transform:
            capitalize;
        }

        .cart-product-price {
          min-width: 105px;

          text-align: right;
        }

        .cart-product-price span {
          display: block;

          color:
            var(--muted);

          font-size: 8px;
          font-weight: 800;

          letter-spacing:
            0.08em;
        }

        .cart-product-price strong {
          display: block;

          margin-top: 5px;

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          font-size: 20px;
          font-weight: 500;

          color:
            #43111f;
        }

        @media (
          max-width: 600px
        ) {
          .cart-product-item {
            grid-template-columns:
              84px
              minmax(0, 1fr);
          }

          .cart-product-image-wrap {
            width: 84px;
            height: 84px;
          }

          .cart-product-price {
            grid-column: 2;

            min-width: 0;

            text-align: left;
          }

          .cart-product-price strong {
            font-size: 17px;
          }

          .cart-product-info h3 {
            font-size: 18px;
          }
        }
      `}</style>
    </article>
  );
}