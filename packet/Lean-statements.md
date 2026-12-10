# Conditional bounds and density in Lean

The following are the types of the two main declarations, with the namespace qualifier omitted. Words use `Fin 3`, in reverse chronological order. The value `M h n` is the least count achieved by any word of length `n`. The suffix width is `2*h-1` in natural-number arithmetic.

```lean
-- bounds
∀ (h : ℕ) (a b : ℤ), 0 < h → 0 ≤ a → a ≤ b → 0 < b →
  Certificate h a b → ∀ n : ℕ,
    a * (n : ℤ) - b * ((2 * h - 1 : ℕ) : ℤ) ≤ b * (M h n : ℤ) ∧
    b * (M h n : ℤ) ≤ a * (n : ℤ)

-- density (type with the parameters made explicit)
∀ (h : ℕ) (a b : ℤ), 0 < h → 0 ≤ a → a ≤ b → 0 < b →
  Certificate h a b →
    Filter.Tendsto (fun n : ℕ => (M h n : ℝ) / (n : ℝ))
      Filter.atTop (𝓝 ((a : ℝ) / (b : ℝ)))
```

`Certificate h a b` is a conjunction. Its first part supplies an integer potential with nonnegative reduced cost on every labeled edge. Its second supplies a positive-length closed labeled walk from a specified vertex whose cost times `b` equals its length times `a`. Taking any linear segment may discard marks at its left end. The first part gives the lower bound and the second gives the upper bound. L1 records the statements. The seven numerical certificates and the sharp additive constant are checked by separate integer computations.
