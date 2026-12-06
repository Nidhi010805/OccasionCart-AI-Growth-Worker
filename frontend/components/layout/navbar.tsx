"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

import {
  ArrowRight,
  Menu,
  ShoppingBag,
  Sparkles,
  X,
} from "lucide-react";

type NavLink = {
  href: string;
  label: string;
  match?: (path: string) => boolean;
};

const NAV_LINKS: NavLink[] = [
  { href: "/", label: "Home", match: (p: string) => p === "/" },
  { href: "/#how-it-works", label: "How it works" },
  {
    href: "/merchant",
    label: "For merchants",
    match: (p: string) => p.startsWith("/merchant"),
  },
];

export default function Navbar() {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  const isShop = pathname.startsWith("/shop");

  function closeMenu() {
    setMobileOpen(false);
  }

  function isActive(link: NavLink) {
    return link.match ? link.match(pathname) : false;
  }

  return (
    <header className="oc-navbar">
      <div className="oc-container oc-navbar-inner">
        {/* BRAND */}
        <Link href="/" className="oc-navbar-brand" onClick={closeMenu}>
          <div className="oc-navbar-logo">
            <ShoppingBag size={19} strokeWidth={1.8} />
          </div>
          <strong>OccasionCart</strong>
        </Link>

        {/* DESKTOP NAV — single source of truth via NAV_LINKS */}
        <nav className="oc-navbar-links">
          {NAV_LINKS.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className={isActive(link) ? "active" : ""}
            >
              {link.label}
            </Link>
          ))}
        </nav>

        {/* DESKTOP RIGHT SIDE */}
        <div className="oc-navbar-actions">
          <Link
            href="/shop"
            className={`oc-navbar-cta ${isShop ? "active" : ""}`}
          >
            <Sparkles size={15} />
            Build My Look
            <ArrowRight size={15} />
          </Link>
        </div>

        {/* MOBILE BUTTON */}
        <button
          type="button"
          className="oc-navbar-menu"
          aria-label={mobileOpen ? "Close navigation" : "Open navigation"}
          onClick={() => setMobileOpen((current) => !current)}
        >
          {mobileOpen ? <X size={21} /> : <Menu size={21} />}
        </button>
      </div>

      {/* MOBILE NAV — same NAV_LINKS array, no duplicated list */}
      {mobileOpen && (
        <div className="oc-navbar-mobile">
          <div className="oc-container">
            <nav>
              {NAV_LINKS.map((link) => (
                <Link key={link.href} href={link.href} onClick={closeMenu}>
                  <span>{link.label}</span>
                  <ArrowRight size={16} />
                </Link>
              ))}
            </nav>

            <Link
              href="/shop"
              className="oc-navbar-mobile-cta"
              onClick={closeMenu}
            >
              <Sparkles size={16} />
              Start Shopping
              <ArrowRight size={16} />
            </Link>
          </div>
        </div>
      )}

      <style jsx global>{`
        .oc-navbar {
          --oc-nav-heading: #4d1425;
          --oc-nav-icon: #681e35;
          --oc-nav-link: #6d5960;
          --oc-nav-link-active: #5b1429;
          --oc-nav-link-active-bg: #f8edef;
          --oc-nav-link-hover-bg: #faf1f2;
          --oc-nav-underline: #6f2038;
          --oc-nav-mobile-text: #5b4249;
          --oc-nav-border: rgba(95, 53, 63, 0.1);
          --oc-nav-cta-border: #61172e;
          --oc-nav-cta-grad-start: #721f39;
          --oc-nav-cta-grad-end: #521326;
          --oc-nav-cta-shadow: rgba(82, 19, 38, 0.15);
          --oc-nav-cta-shadow-hover: rgba(82, 19, 38, 0.2);
          --oc-font-serif: Georgia, "Times New Roman", serif;

          position: sticky;
          top: 0;
          z-index: 100;

          width: 100%;

          border-bottom: 1px solid var(--oc-nav-border);
          background: rgba(255, 252, 249, 0.94);

          backdrop-filter: blur(18px);
          -webkit-backdrop-filter: blur(18px);

          box-shadow: 0 4px 24px rgba(72, 28, 40, 0.035);
        }

        .oc-navbar-inner {
          height: 78px;
          display: flex;
          align-items: center;
          gap: 30px;
        }

        /* BRAND */
        .oc-navbar-brand {
          flex-shrink: 0;
          display: inline-flex;
          align-items: center;
          gap: 11px;
          color: var(--oc-nav-heading);
          text-decoration: none;
        }

        .oc-navbar-logo {
          width: 40px;
          height: 40px;
          display: grid;
          place-items: center;
          border: 1px solid #dfc8cd;
          border-radius: 11px;
          background: linear-gradient(145deg, #fff9f8, #f5e6e9);
          color: var(--oc-nav-icon);
          box-shadow: 0 5px 14px rgba(82, 19, 38, 0.07);
          transition: transform 160ms ease;
        }

        .oc-navbar-brand:hover .oc-navbar-logo {
          transform: rotate(-6deg) scale(1.04);
        }

        .oc-navbar-brand strong {
          font-family: var(--oc-font-serif);
          font-size: 23px;
          line-height: 1;
          font-weight: 600;
          letter-spacing: -0.025em;
        }

        /* CENTER NAVIGATION */
        .oc-navbar-links {
          display: flex;
          align-items: center;
          gap: 7px;
          margin-left: 24px;
        }

        .oc-navbar-links a {
          position: relative;
          padding: 10px 13px;
          border-radius: 9px;
          color: var(--oc-nav-link);
          text-decoration: none;
          font-size: 14px;
          line-height: 1.2;
          font-weight: 600;
          transition: color 150ms ease, background 150ms ease;
        }

        .oc-navbar-links a:hover {
          color: var(--oc-nav-link-active);
          background: var(--oc-nav-link-hover-bg);
        }

        .oc-navbar-links a.active {
          color: var(--oc-nav-link-active);
          background: var(--oc-nav-link-active-bg);
        }

        .oc-navbar-links a.active::after {
          content: "";
          position: absolute;
          left: 50%;
          bottom: 3px;
          width: 18px;
          height: 2px;
          transform: translateX(-50%);
          border-radius: 999px;
          background: var(--oc-nav-underline);
        }

        /* RIGHT SIDE */
        .oc-navbar-actions {
          margin-left: auto;
          display: flex;
          align-items: center;
          gap: 14px;
        }

        .oc-navbar-cta {
          min-height: 44px;
          padding: 0 18px;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 8px;
          border: 1px solid var(--oc-nav-cta-border);
          border-radius: 11px;
          background: linear-gradient(
            135deg,
            var(--oc-nav-cta-grad-start),
            var(--oc-nav-cta-grad-end)
          );
          color: #ffffff;
          text-decoration: none;
          font-size: 13px;
          line-height: 1;
          font-weight: 750;
          white-space: nowrap;
          box-shadow: 0 7px 18px var(--oc-nav-cta-shadow);
          transition: transform 150ms ease, box-shadow 150ms ease;
        }

        .oc-navbar-cta:hover {
          transform: translateY(-1px);
          box-shadow: 0 10px 23px var(--oc-nav-cta-shadow-hover);
        }

        .oc-navbar-cta.active {
          box-shadow: 0 0 0 3px rgba(112, 31, 57, 0.1),
            0 8px 20px rgba(82, 19, 38, 0.16);
        }

        /* MOBILE BUTTON */
        .oc-navbar-menu {
          display: none;
          width: 42px;
          height: 42px;
          margin-left: auto;
          border: 1px solid #e4d5d2;
          border-radius: 10px;
          background: #fffaf8;
          color: var(--oc-nav-link-active);
          cursor: pointer;
          place-items: center;
          transition: transform 150ms ease;
        }

        .oc-navbar-menu:active {
          transform: scale(0.94);
        }

        /* MOBILE MENU */
        .oc-navbar-mobile {
          display: none;
          border-top: 1px solid #eee1de;
          background: rgba(255, 252, 249, 0.98);
          box-shadow: 0 16px 35px rgba(66, 26, 37, 0.08);
          animation: oc-nav-mobile-in 180ms ease;
        }

        @keyframes oc-nav-mobile-in {
          from {
            opacity: 0;
            transform: translateY(-6px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        .oc-navbar-mobile > div {
          padding-top: 12px;
          padding-bottom: 16px;
        }

        .oc-navbar-mobile nav {
          display: grid;
        }

        .oc-navbar-mobile nav a {
          min-height: 50px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          border-bottom: 1px solid #f0e5e2;
          color: var(--oc-nav-mobile-text);
          text-decoration: none;
          font-size: 14px;
          font-weight: 650;
          transition: color 150ms ease, padding-left 150ms ease;
        }

        .oc-navbar-mobile nav a:hover {
          color: var(--brand);
          padding-left: 4px;
        }

        .oc-navbar-mobile-cta {
          min-height: 48px;
          margin-top: 14px;
          padding: 0 16px;
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 8px;
          border-radius: 11px;
          background: linear-gradient(
            135deg,
            var(--oc-nav-cta-grad-start),
            var(--oc-nav-cta-grad-end)
          );
          color: #ffffff;
          text-decoration: none;
          font-size: 13px;
          font-weight: 750;
        }

        /* RESPONSIVE */
        @media (max-width: 900px) {
          .oc-navbar-links {
            margin-left: 5px;
          }

          .oc-navbar-links a {
            padding: 9px 9px;
            font-size: 13px;
          }
        }

        @media (max-width: 820px) {
          .oc-navbar-inner {
            height: 72px;
          }

          .oc-navbar-links,
          .oc-navbar-actions {
            display: none;
          }

          .oc-navbar-menu {
            display: grid;
          }

          .oc-navbar-mobile {
            display: block;
          }
        }

        @media (max-width: 480px) {
          .oc-navbar-inner {
            height: 66px;
          }

          .oc-navbar-logo {
            width: 36px;
            height: 36px;
          }

          .oc-navbar-brand strong {
            font-size: 20px;
          }

          .oc-navbar-menu {
            width: 39px;
            height: 39px;
          }
        }
      `}</style>
    </header>
  );
}