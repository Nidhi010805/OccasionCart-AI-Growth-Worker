"use client";

import { useState } from "react";
import {
  Gem,
  Handbag,
  Shirt,
  ShoppingBag,
} from "lucide-react";

type ProductImageProps = {
  imageUrl?: string | null;
  name: string;
  category: string;
  size?: "sm" | "md" | "lg";
};

export function ProductImage({
  imageUrl,
  name,
  category,
  size = "md",
}: ProductImageProps) {
  const [imageFailed, setImageFailed] =
    useState(false);

  const dimensions = {
    sm: 56,
    md: 72,
    lg: 110,
  };

  const dimension =
    dimensions[size];

  const showImage =
    Boolean(imageUrl) &&
    !imageFailed;

  return (
    <div
      className="product-image"
      style={{
        width: dimension,
        height: dimension,
      }}
    >
      {showImage ? (
        <img
          src={imageUrl!}
          alt={name}
          loading="lazy"
          onError={() =>
            setImageFailed(true)
          }
        />
      ) : (
        <ProductFallback
          category={category}
        />
      )}

      <style jsx>{`
        .product-image {
          flex-shrink: 0;
          overflow: hidden;

          display: grid;
          place-items: center;

          border: 1px solid
            var(--border);

          border-radius: 14px;

          background: linear-gradient(
            135deg,
            #eee0da,
            #faf7f4
          );

          color: var(--brand);
        }

        .product-image img {
          width: 100%;
          height: 100%;
          display: block;
          object-fit: cover;
        }
      `}</style>
    </div>
  );
}

function ProductFallback({
  category,
}: {
  category: string;
}) {
  const normalized =
    category.toUpperCase();

  if (
    normalized === "JEWELLERY"
  ) {
    return <Gem size={25} />;
  }

  if (
    normalized === "CLUTCH" ||
    normalized === "BAG"
  ) {
    return (
      <Handbag size={25} />
    );
  }

  if (
    normalized === "OUTFIT" ||
    normalized === "CLOTHING"
  ) {
    return <Shirt size={25} />;
  }

  return (
    <ShoppingBag size={25} />
  );
}