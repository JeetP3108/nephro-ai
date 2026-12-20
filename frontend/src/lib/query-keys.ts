export const queryKeys = {
  health: ["health"] as const,
  ready: ["ready"] as const,
  stats: ["system-stats"] as const,
  mlflow: ["system-mlflow"] as const,
  models: ["models"] as const,
  model: (id: string) => ["models", id] as const,
  predictions: (params: Record<string, unknown>) => ["predictions", params] as const,
  prediction: (id: string) => ["predictions", id] as const,
  evaluation: ["evaluation"] as const,
  confusionMatrix: ["evaluation", "confusion-matrix"] as const,
  feedback: (params: Record<string, unknown>) => ["feedback", params] as const,
};
