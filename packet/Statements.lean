import Mathlib

open scoped Topology

namespace Endpoints

abbrev Letter := Fin 3
abbrev Word := List Letter
abbrev L (h : ℕ) := 2 * h - 1

def parikh (w : Word) (c : Letter) : ℕ := w.count c

/-- The block has already been cut to length `2*k` by the caller. -/
def sameHalves (k : ℕ) (block : Word) : Prop :=
  ∀ c : Letter, parikh (block.take k) c = parikh (block.drop k) c

/-- Bounded existence over the possible half-lengths. -/
def Hit (h : ℕ) (w : Word) : Prop :=
  ∃ k : Fin (h + 1), 0 < k.val ∧ 2 * k.val ≤ w.length ∧
    sameHalves k.val (w.take (2 * k.val))

instance (h : ℕ) (w : Word) : Decidable (Hit h w) := by
  unfold Hit sameHalves
  infer_instance

def vote (h : ℕ) (w : Word) : ℕ := if Hit h w then 1 else 0

def N (h : ℕ) : Word → ℕ
  | [] => 0
  | x :: w => N h w + vote h (x :: w)

private theorem hasCount (h n : ℕ) :
    ∃ j : ℕ, ∃ w : Word, w.length = n ∧ N h w = j :=
  ⟨_, List.replicate n (0 : Letter), by simp, rfl⟩

noncomputable def M (h n : ℕ) : ℕ := by
  classical
  exact Nat.find (hasCount h n)

abbrev Vertex (h : ℕ) := {w : Word // w.length = L h}

def step {h : ℕ} (v : Vertex h) (x : Letter) : Vertex h :=
  ⟨(x :: v.val).take (L h), by
    simp only [List.length_take, List.length_cons, v.property]; omega⟩

def cost {h : ℕ} (v : Vertex h) (x : Letter) : ℕ :=
  vote h (x :: v.val)

/-- Process the first `m` labels, in increasing time order. -/
def run {h : ℕ} (v : Vertex h) (x : ℕ → Letter) : ℕ → Vertex h
  | 0 => v
  | i + 1 => step (run v x i) (x i)

def walkLabel {p : ℕ} (xs : Fin p → Letter) (i : ℕ) : Letter :=
  if hi : i < p then xs ⟨i, hi⟩ else 0

def Potential (h : ℕ) (a b : ℤ) : Prop :=
  ∃ P : Vertex h → ℤ, ∀ (v : Vertex h) (x : Letter),
    0 ≤ b * (cost v x : ℤ) - a + P (step v x) - P v

def walkCost {h : ℕ} (v : Vertex h) (x : ℕ → Letter) (i : ℕ) : ℤ :=
  cost (run v x i) (x i)

def ClosedOptimal (h : ℕ) (a b : ℤ) : Prop :=
  ∃ (p : ℕ) (v : Vertex h) (xs : Fin p → Letter), 0 < p ∧
    run v (walkLabel xs) p = v ∧
    b * (∑ i ∈ Finset.range p, walkCost v (walkLabel xs) i) = a * (p : ℤ)


def Certificate (h : ℕ) (a b : ℤ) : Prop := Potential h a b ∧ ClosedOptimal h a b
/-- Finite-length conclusion, conditional on both parts of the certificate. -/
def BoundsStatement : Prop :=
  ∀ (h : ℕ) (a b : ℤ), 0 < h → 0 ≤ a → a ≤ b → 0 < b →
    Certificate h a b → ∀ n : ℕ,
      a * (n : ℤ) - b * ((2 * h - 1 : ℕ) : ℤ) ≤ b * (M h n : ℤ) ∧
      b * (M h n : ℤ) ≤ a * (n : ℤ)

/-- Asymptotic conclusion for a fixed half-length cap. -/
def DensityStatement : Prop :=
  ∀ (h : ℕ) (a b : ℤ), 0 < h → 0 ≤ a → a ≤ b → 0 < b →
    Certificate h a b →
    Filter.Tendsto (fun n : ℕ => (M h n : ℝ) / (n : ℝ))
      Filter.atTop (𝓝 ((a : ℝ) / (b : ℝ)))

end Endpoints
