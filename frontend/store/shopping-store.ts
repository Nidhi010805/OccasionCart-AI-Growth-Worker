"use client";

import { create } from "zustand";
import { persist } from "zustand/middleware";

import type {
  AgentCart,
  CompleteLookPlan,
  ShoppingIntent,
} from "@/lib/types/agent";

import type {
  Approval,
  PaymentVerifyResponse,
} from "@/lib/types/checkout";

interface ShoppingState {
  prompt: string;

  intent: ShoppingIntent | null;
  plan: CompleteLookPlan | null;
  cart: AgentCart | null;

  approval: Approval | null;

  payment:
    | PaymentVerifyResponse
    | null;

  isLoading: boolean;
  error: string | null;

  setPrompt: (
    prompt: string
  ) => void;

  setIntent: (
    intent: ShoppingIntent | null
  ) => void;

  setPlan: (
    plan: CompleteLookPlan | null
  ) => void;

  setCart: (
    cart: AgentCart | null
  ) => void;

  setApproval: (
    approval: Approval | null
  ) => void;

  setPayment: (
    payment:
      | PaymentVerifyResponse
      | null
  ) => void;

  setLoading: (
    loading: boolean
  ) => void;

  setError: (
    error: string | null
  ) => void;

  reset: () => void;
}

export const useShoppingStore =
  create<ShoppingState>()(
    persist(
      (set) => ({
        prompt: "",

        intent: null,
        plan: null,
        cart: null,

        approval: null,
        payment: null,

        isLoading: false,
        error: null,

        setPrompt: (prompt) =>
          set({ prompt }),

        setIntent: (intent) =>
          set({ intent }),

        setPlan: (plan) =>
          set({ plan }),

        setCart: (cart) =>
          set({
            cart,

            // Cart change means previous
            // approval/payment UI state
            // should not be trusted.
            approval: null,
            payment: null,
          }),

        setApproval: (approval) =>
          set({ approval }),

        setPayment: (payment) =>
          set({ payment }),

        setLoading: (
          isLoading
        ) =>
          set({ isLoading }),

        setError: (error) =>
          set({ error }),

        reset: () =>
          set({
            prompt: "",
            intent: null,
            plan: null,
            cart: null,
            approval: null,
            payment: null,
            isLoading: false,
            error: null,
          }),
      }),
      {
        name:
          "occasioncart-shopping",

        partialize: (
          state
        ) => ({
          prompt: state.prompt,
          intent: state.intent,
          plan: state.plan,
          cart: state.cart,
          approval:
            state.approval,
          payment:
            state.payment,
        }),
      }
    )
  );