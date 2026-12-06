import type {
  ReactNode,
} from "react";

export function CategorySection({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: ReactNode;
}) {
  return (
    <section className="category-section">
      <div className="category-section-heading">
        <div>
          <span>
            CATEGORY
          </span>

          <h2>
            {title}
          </h2>

          {subtitle && (
            <p>
              {subtitle}
            </p>
          )}
        </div>
      </div>

      <div className="category-section-grid">
        {children}
      </div>

      <style jsx>{`
        .category-section {
          display: grid;
          gap: 14px;
        }

        .category-section-heading
          span {
          color:
            var(--muted);

          font-size: 10px;
          font-weight: 800;

          letter-spacing:
            0.11em;
        }

        .category-section-heading
          h2 {
          margin:
            5px 0 4px;

          font-size: 27px;
        }

        .category-section-heading
          p {
          margin: 0;

          color:
            var(--muted);

          font-size: 13px;
        }

        .category-section-grid {
          display: grid;

          grid-template-columns:
            repeat(
              2,
              minmax(0, 1fr)
            );

          gap: 12px;
        }

        @media (
          max-width: 700px
        ) {
          .category-section-grid {
            grid-template-columns:
              1fr;
          }
        }
      `}</style>
    </section>
  );
}