import { describe, expect, it } from "vitest";
import { loginSchema } from "./lib/schemas";

describe("login", () => {
  it("rechaza un correo vacio", () => {
    const parsed = loginSchema.safeParse({ email: "", password: "ValidPassw0rd!" });
    expect(parsed.success).toBe(false);
  });
});
