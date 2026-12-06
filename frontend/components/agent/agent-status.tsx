import {
  CheckCircle2,
  LoaderCircle,
  TriangleAlert,
} from "lucide-react";

export function AgentStatus({
  type,
  message,
}: {
  type:
    | "loading"
    | "success"
    | "error";
  message: string;
}) {
  const icon =
    type === "loading" ? (
      <LoaderCircle size={18} />
    ) : type === "success" ? (
      <CheckCircle2 size={18} />
    ) : (
      <TriangleAlert size={18} />
    );

  return (
    <div
      className="oc-card"
      style={{
        padding: 14,
        display: "flex",
        gap: 9,
        alignItems: "center",
      }}
    >
      {icon}

      <span>{message}</span>
    </div>
  );
}