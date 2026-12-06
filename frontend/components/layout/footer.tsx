"use client";

import Link from "next/link";
import { ShieldCheck, ShoppingBag } from "lucide-react";

const FOOTER_LINK_GROUPS = [
  {
    label: "Shop",
    links: [
      { href: "/shop", label: "Build My Look" },
      { href: "/shop/cart", label: "My Cart" },
    ],
  },
  {
    label: "Merchant",
    links: [
      { href: "/merchant", label: "Merchant Portal" },
      { href: "/merchant/analytics", label: "Analytics" },
    ],
  },
  {
    label: "Company",
    links: [
      { href: "/about", label: "About" },
      { href: "/contact", label: "Contact" },
    ],
  },
];

export function Footer() {
  const year = new Date().getFullYear();

  return (
    <footer className="oc-footer">
      <div className="oc-container oc-footer-inner">
        {/* BRAND */}
        <div className="oc-footer-brand">
          <Link href="/" className="oc-footer-brand-link">
            <div className="oc-footer-logo">
              <ShoppingBag size={18} strokeWidth={1.8} />
            </div>
            <span>OccasionCart</span>
          </Link>

          <p>
            Occasion shopping made effortless — catalog-backed
            products, thoughtful curation, and final approval
            always in your hands.
          </p>
        </div>

        {/* LINKS */}
        <div className="oc-footer-links">
          {FOOTER_LINK_GROUPS.map((group) => (
            <div className="oc-footer-link-group" key={group.label}>
              <span className="oc-footer-label">{group.label}</span>
              {group.links.map((link) => (
                <Link href={link.href} key={link.href}>
                  {link.label}
                </Link>
              ))}
            </div>
          ))}
        </div>
      </div>

      {/* BOTTOM BAR */}
      <div className="oc-footer-bottom">
        <div className="oc-container oc-footer-bottom-inner">
          <span>© {year} OccasionCart. All rights reserved.</span>
          <div className="oc-footer-bottom-trust">
            <ShieldCheck size={13} />
            Secure commerce, bounded by policy.
          </div>
        </div>
      </div>

      <style jsx global>{`
        .oc-footer {
          --oc-heading: #471322;
          --oc-text-muted: #79666b;
          --oc-link: #5d454c;
          --oc-label: #987680;
          --oc-bottom-text: #887277;
          --oc-border: rgba(93, 44, 58, 0.12);
          --oc-border-soft: rgba(95, 53, 63, 0.1);
          --oc-font-serif: Georgia, "Times New Roman", serif;

          margin-top: 96px;
          border-top: 1px solid var(--oc-border);
          background: #faf5f2;
        }

        .oc-footer-inner {
          display: grid;
          grid-template-columns: minmax(0, 1fr) minmax(0, 1.3fr);
          gap: 56px;

          padding-top: 56px;
          padding-bottom: 48px;
        }

        /* BRAND */
        .oc-footer-brand {
          max-width: 340px;
        }

        .oc-footer-brand-link {
          display: inline-flex;
          align-items: center;
          gap: 10px;

          text-decoration: none;
          color: var(--oc-heading);
        }

        .oc-footer-logo {
          width: 36px;
          height: 36px;
          flex-shrink: 0;
          display: grid;
          place-items: center;
          border: 1px solid #dec9ce;
          border-radius: 10px;
          background: linear-gradient(145deg, #fffdfc, #f8ece9);
          color: var(--brand);
        }

        .oc-footer-brand-link span {
          font-family: var(--oc-font-serif);
          font-size: 20px;
          font-weight: 600;
          letter-spacing: -0.02em;
        }

        .oc-footer-brand p {
          margin: 14px 0 0;
          color: var(--oc-text-muted);
          font-size: 13.5px;
          line-height: 1.7;
        }

        /* LINKS */
        .oc-footer-links {
          display: grid;
          grid-template-columns: repeat(3, minmax(0, 1fr));
          gap: 24px;
        }

        .oc-footer-link-group {
          display: flex;
          flex-direction: column;
          align-items: flex-start;
          gap: 12px;
        }

        .oc-footer-label {
          margin-bottom: 2px;
          color: var(--oc-label);
          font-size: 11px;
          font-weight: 700;
          letter-spacing: 0.06em;
        }

        .oc-footer-links a {
          position: relative;
          width: fit-content;
          color: var(--oc-link);
          text-decoration: none;
          font-size: 13.5px;
          font-weight: 500;
          transition: color 150ms ease;
        }

        .oc-footer-links a:hover {
          color: var(--brand);
        }

        /* BOTTOM BAR */
        .oc-footer-bottom {
          border-top: 1px solid var(--oc-border-soft);
        }

        .oc-footer-bottom-inner {
          min-height: 58px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 16px;

          color: var(--oc-bottom-text);
          font-size: 12px;
        }

        .oc-footer-bottom-trust {
          display: inline-flex;
          align-items: center;
          gap: 6px;
        }

        /* TABLET */
        @media (max-width: 780px) {
          .oc-footer-inner {
            grid-template-columns: 1fr;
            gap: 36px;
          }
        }

        /* MOBILE */
        @media (max-width: 560px) {
          .oc-footer {
            margin-top: 64px;
          }

          .oc-footer-inner {
            padding-top: 40px;
            padding-bottom: 32px;
          }

          .oc-footer-brand {
            max-width: none;
          }

          .oc-footer-links {
            grid-template-columns: repeat(2, minmax(0, 1fr));
            row-gap: 28px;
          }

          .oc-footer-bottom-inner {
            min-height: auto;
            padding-top: 16px;
            padding-bottom: 16px;
            flex-direction: column;
            align-items: flex-start;
            gap: 8px;
          }
        }
      `}</style>
    </footer>
  );
}