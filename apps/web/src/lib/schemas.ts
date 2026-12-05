import { z } from "zod";

export const loginSchema = z.object({
  email: z.string().email("Correo no valido"),
  password: z.string().min(12, "Minimo 12 caracteres").max(128),
});

export type LoginValues = z.infer<typeof loginSchema>;
