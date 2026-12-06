"use client";

import { useState } from "react";
import {
  Bell,
  Building2,
  Check,
  CreditCard,
  Save,
  ShieldCheck,
} from "lucide-react";

export default function SettingsPage() {
  const [saved, setSaved] = useState(false);

  const [settings, setSettings] = useState({
    storeName: "OccasionCart AI",
    email: "merchant@occasioncart.ai",
    paymentAlerts: true,
    checkoutAlerts: true,
    recoveryAlerts: false,
    autoRecovery: true,
  });

  function toggle(name) {
    setSettings((current) => ({
      ...current,
      [name]: !current[name],
    }));
  }

  function handleSave() {
    setSaved(true);

    setTimeout(() => {
      setSaved(false);
    }, 2000);
  }

  return (
    <main className="settings-page">
      <div className="settings-container">

        {/* HEADER */}
        <header className="settings-header">
          <div>
            <div className="settings-eyebrow">
              SETTINGS
            </div>

            <h1>Merchant Settings</h1>

            <p>
              Manage your merchant profile,
              notifications, checkout preferences
              and payment configuration.
            </p>
          </div>

          <button
            className="save-button"
            onClick={handleSave}
          >
            {saved ? (
              <>
                <Check size={16} />
                Saved
              </>
            ) : (
              <>
                <Save size={16} />
                Save Changes
              </>
            )}
          </button>
        </header>

        <div className="settings-grid">

          {/* PROFILE */}
          <section className="settings-card">
            <div className="card-heading">
              <div className="card-icon">
                <Building2 size={19} />
              </div>

              <div>
                <span>PROFILE</span>
                <h2>Merchant Profile</h2>
              </div>
            </div>

            <label className="field">
              <span>Store Name</span>

              <input
                value={settings.storeName}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    storeName: e.target.value,
                  })
                }
              />
            </label>

            <label className="field">
              <span>Merchant Email</span>

              <input
                type="email"
                value={settings.email}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    email: e.target.value,
                  })
                }
              />
            </label>

            <label className="field">
              <span>Currency</span>

              <select defaultValue="INR">
                <option value="INR">
                  INR — Indian Rupee
                </option>
                <option value="USD">
                  USD — US Dollar
                </option>
              </select>
            </label>
          </section>

          {/* NOTIFICATIONS */}
          <section className="settings-card">
            <div className="card-heading">
              <div className="card-icon">
                <Bell size={19} />
              </div>

              <div>
                <span>NOTIFICATIONS</span>
                <h2>Merchant Alerts</h2>
              </div>
            </div>

            <SettingRow
              title="Payment alerts"
              description="Notify when a payment succeeds or fails."
              active={settings.paymentAlerts}
              onClick={() =>
                toggle("paymentAlerts")
              }
            />

            <SettingRow
              title="Checkout block alerts"
              description="Notify when a checkout is blocked."
              active={settings.checkoutAlerts}
              onClick={() =>
                toggle("checkoutAlerts")
              }
            />

            <SettingRow
              title="Recovery alerts"
              description="Notify when a cart needs recovery."
              active={settings.recoveryAlerts}
              onClick={() =>
                toggle("recoveryAlerts")
              }
            />
          </section>

          {/* CHECKOUT */}
          <section className="settings-card">
            <div className="card-heading">
              <div className="card-icon">
                <ShieldCheck size={19} />
              </div>

              <div>
                <span>CHECKOUT SAFETY</span>
                <h2>Checkout Rules</h2>
              </div>
            </div>

            <SettingRow
              title="Automatic cart recovery"
              description="Recover carts when stock or prices change."
              active={settings.autoRecovery}
              onClick={() =>
                toggle("autoRecovery")
              }
            />

            <InfoRow
              title="Checkout verification"
              description="Verify stock and cart totals before payment."
              status="Enabled"
            />

            <InfoRow
              title="Payment verification"
              description="Verify payment before marking orders as paid."
              status="Enabled"
            />
          </section>

          {/* PAYMENT */}
          <section className="settings-card">
            <div className="card-heading">
              <div className="card-icon">
                <CreditCard size={19} />
              </div>

              <div>
                <span>PAYMENTS</span>
                <h2>Payment Configuration</h2>
              </div>
            </div>

            <InfoRow
              title="Razorpay"
              description="Primary payment gateway."
              status="Connected"
            />

            <InfoRow
              title="Currency"
              description="Checkout transaction currency."
              status="INR"
            />

            <InfoRow
              title="Payment Capture"
              description="Payment verification is active."
              status="Active"
            />
          </section>
        </div>
      </div>

      <style jsx global>{`
        .settings-page {
          min-height: 100vh;
          padding: 42px 38px 90px;
          background: #fbf8f6;
        }

        .settings-container {
          width: 100%;
          max-width: 1180px;
        }

        .settings-header {
          display: flex;
          justify-content: space-between;
          align-items: flex-start;
          gap: 24px;
          margin-bottom: 28px;
        }

        .settings-eyebrow,
        .card-heading span {
          margin-bottom: 7px;
          color: var(--muted);
          font-size: 10px;
          font-weight: 800;
          letter-spacing: 0.13em;
        }

        .settings-header h1 {
          margin: 0;
          color: #541023;
          font-size: 44px;
          letter-spacing: -0.035em;
        }

        .settings-header p {
          max-width: 570px;
          margin: 9px 0 0;
          color: var(--muted);
          font-size: 13px;
          line-height: 1.6;
        }

        .save-button {
          min-height: 42px;
          padding: 0 17px;
          display: flex;
          align-items: center;
          gap: 8px;
          border: 0;
          border-radius: 9px;
          background: #6f263c;
          color: white;
          cursor: pointer;
          font-weight: 700;
        }

        .settings-grid {
          display: grid;
          grid-template-columns:
            repeat(2, minmax(0, 1fr));
          gap: 18px;
        }

        .settings-card {
          padding: 22px;
          border: 1px solid var(--border);
          border-radius: 14px;
          background: #fffdfb;
        }

        .card-heading {
          display: flex;
          align-items: center;
          gap: 12px;
          margin-bottom: 22px;
        }

        .card-icon {
          width: 40px;
          height: 40px;
          display: grid;
          place-items: center;
          flex-shrink: 0;
          border-radius: 10px;
          background: var(--brand-soft);
          color: var(--brand);
        }

        .card-heading span {
          display: block;
        }

        .card-heading h2 {
          margin: 0;
          color: #541023;
          font-size: 19px;
        }

        .field {
          display: grid;
          gap: 7px;
          margin-top: 15px;
        }

        .field > span {
          color: #541023;
          font-size: 11px;
          font-weight: 700;
        }

        .field input,
        .field select {
          width: 100%;
          height: 43px;
          padding: 0 12px;
          border: 1px solid var(--border);
          border-radius: 9px;
          outline: none;
          background: white;
          color: #541023;
        }

        .field input:focus,
        .field select:focus {
          border-color: #6f263c;
        }

        .setting-row {
          min-height: 72px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 20px;
          padding: 14px 0;
          border-top: 1px solid var(--border);
        }

        .setting-row:first-of-type {
          border-top: 0;
        }

        .setting-row strong {
          color: #541023;
          font-size: 12px;
        }

        .setting-row p {
          max-width: 350px;
          margin: 5px 0 0;
          color: var(--muted);
          font-size: 10px;
          line-height: 1.5;
        }

        .toggle {
          position: relative;
          width: 44px;
          height: 25px;
          flex-shrink: 0;
          border: 0;
          border-radius: 20px;
          background: #ddd2d5;
          cursor: pointer;
        }

        .toggle span {
          position: absolute;
          top: 3px;
          left: 3px;
          width: 19px;
          height: 19px;
          border-radius: 50%;
          background: white;
          transition: 0.18s;
        }

        .toggle.active {
          background: #6f263c;
        }

        .toggle.active span {
          transform: translateX(19px);
        }

        .status {
          flex-shrink: 0;
          padding: 6px 10px;
          border-radius: 20px;
          background: #edf8f1;
          color: #207544;
          font-size: 9px;
          font-weight: 800;
        }

        @media (max-width: 900px) {
          .settings-grid {
            grid-template-columns: 1fr;
          }
        }

        @media (max-width: 650px) {
          .settings-page {
            padding: 28px 16px 70px;
          }

          .settings-header {
            flex-direction: column;
          }

          .settings-header h1 {
            font-size: 36px;
          }

          .save-button {
            width: 100%;
            justify-content: center;
          }
        }
      `}</style>
    </main>
  );
}

function SettingRow({
  title,
  description,
  active,
  onClick,
}) {
  return (
    <div className="setting-row">
      <div>
        <strong>{title}</strong>
        <p>{description}</p>
      </div>

      <button
        type="button"
        className={`toggle ${
          active ? "active" : ""
        }`}
        onClick={onClick}
      >
        <span />
      </button>
    </div>
  );
}

function InfoRow({
  title,
  description,
  status,
}) {
  return (
    <div className="setting-row">
      <div>
        <strong>{title}</strong>
        <p>{description}</p>
      </div>

      <span className="status">
        {status}
      </span>
    </div>
  );
}