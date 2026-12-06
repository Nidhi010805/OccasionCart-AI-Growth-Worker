"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  BarChart3,
  Bot,
  ScrollText,
  Settings,
  ShoppingBag,
  Sparkles,
} from "lucide-react";

export default function MerchantLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();

  const links = [
    {
      href: "/merchant",
      label: "Dashboard",
      icon: LayoutDashboard,
    },
    {
      href: "/merchant/analytics",
      label: "Analytics",
      icon: BarChart3,
    },
    {
      href: "/merchant/growth",
      label: "AI Growth Worker",
      icon: Sparkles,
    },
    {
      href: "/merchant/agent-commerce",
      label: "AI Buyer Gateway",
      icon: Bot,
    },
    {
      href: "/merchant/audit",
      label: "Audit Trail",
      icon: ScrollText,
    },
    {
      href: "/merchant/settings",
      label: "Settings",
      icon: Settings,
    },
  ];

  const isActive = (href: string) => {
    if (href === "/merchant") {
      return pathname === "/merchant";
    }

    return pathname.startsWith(href);
  };

  return (
    <div className="merchant-shell">
      <aside className="merchant-sidebar">
        <div className="merchant-brand">
          <div className="merchant-logo">OC</div>

          <div>
            <strong>OccasionCart</strong>
            <span>Merchant Portal</span>
          </div>
        </div>

        <nav className="merchant-nav">
          {links.map((item) => {
            const Icon = item.icon;
            const active = isActive(item.href);

            return (
              <Link
                key={item.href}
                href={item.href}
                className={`merchant-nav-link ${
                  active ? "active" : ""
                }`}
              >
                <Icon size={18} />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="merchant-sidebar-bottom">
          <Link
            href="/shop"
            className="merchant-shop-link"
          >
            <ShoppingBag size={17} />
            <span>Back to shopper</span>
          </Link>
        </div>
      </aside>

      <main className="merchant-content">
        {children}
      </main>

      <style jsx global>{`
        .merchant-shell {
          min-height: 100vh;
          display: flex;
          background: #fbf8f6;
        }

        .merchant-sidebar {
          width: 250px;
          min-height: 100vh;
          position: sticky;
          top: 0;
          align-self: flex-start;
          display: flex;
          flex-direction: column;
          padding: 24px 16px;
          border-right: 1px solid #eadfe0;
          background: #fffdfb;
          flex-shrink: 0;
        }

        .merchant-brand {
          display: flex;
          align-items: center;
          gap: 11px;
          padding: 4px 8px 24px;
          border-bottom: 1px solid #f0e5e4;
        }

        .merchant-logo {
          width: 39px;
          height: 39px;
          display: grid;
          place-items: center;
          border-radius: 11px;
          background: #5b1026;
          color: #ffffff;
          font-size: 12px;
          font-weight: 900;
          letter-spacing: 0.04em;
        }

        .merchant-brand strong {
          display: block;
          color: #541023;
          font-size: 14px;
        }

        .merchant-brand span {
          display: block;
          margin-top: 2px;
          color: #8b767c;
          font-size: 10px;
        }

        .merchant-nav {
          display: flex;
          flex-direction: column;
          gap: 5px;
          margin-top: 22px;
        }

        .merchant-nav-link {
          display: flex;
          align-items: center;
          gap: 11px;
          padding: 11px 12px;
          border-radius: 10px;
          color: #756166;
          text-decoration: none;
          font-size: 13px;
          font-weight: 600;
          transition:
            background 0.2s,
            color 0.2s;
        }

        .merchant-nav-link:hover {
          background: #f9f0f2;
          color: #5b1026;
        }

        .merchant-nav-link.active {
          background: #f5e8ec;
          color: #5b1026;
          font-weight: 800;
        }

        .merchant-sidebar-bottom {
          margin-top: auto;
          padding-top: 20px;
          border-top: 1px solid #f0e5e4;
        }

        .merchant-shop-link {
          display: flex;
          align-items: center;
          gap: 10px;
          padding: 11px 12px;
          border-radius: 10px;
          color: #756166;
          text-decoration: none;
          font-size: 12px;
          font-weight: 700;
        }

        .merchant-shop-link:hover {
          background: #f9f0f2;
          color: #5b1026;
        }

        .merchant-content {
          flex: 1;
          min-width: 0;
          min-height: 100vh;
        }

        @media (max-width: 820px) {
          .merchant-sidebar {
            width: 74px;
            padding: 20px 10px;
          }

          .merchant-brand > div:last-child,
          .merchant-nav-link span,
          .merchant-shop-link span {
            display: none;
          }

          .merchant-brand {
            justify-content: center;
            padding-left: 0;
            padding-right: 0;
          }

          .merchant-nav-link,
          .merchant-shop-link {
            justify-content: center;
          }
        }
      `}</style>
    </div>
  );
}