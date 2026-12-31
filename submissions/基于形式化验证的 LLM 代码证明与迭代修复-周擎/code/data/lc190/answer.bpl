// Verify 32-bit reversal.

function Pow2(k: int) returns (int);

axiom Pow2(0) == 1;

axiom (forall k: int :: 0 <= k ==> Pow2(k + 1) == 2 * Pow2(k));
function ReversedBitPrefix(n: int, k: int) returns (int);

axiom (forall n: int :: ReversedBitPrefix(n, 0) == 0);

axiom (forall n: int, k: int :: 0 <= k && k < 32 ==>
  ReversedBitPrefix(n, k + 1) == ReversedBitPrefix(n, k) +
    ((n div Pow2(k)) mod 2) * Pow2(31 - k));

function ReverseBitState(input: int, k: int, work: int, rev: int)
  returns (bool);

axiom (forall input: int :: 0 <= input ==>
  ReverseBitState(input, 0, input, 0));

axiom (forall input: int, k: int, work: int, rev: int ::
  ReverseBitState(input, k, work, rev) &&
  0 <= k && k < 32 && 0 < work ==>
  ReverseBitState(input, k + 1, work div 2,
    rev + (work mod 2) * Pow2(31 - k)));

axiom (forall input: int, k: int, work: int, rev: int ::
  ReverseBitState(input, k, work, rev) && 0 <= k && k <= 32 &&
  (k == 32 || work == 0) ==> rev == ReversedBitPrefix(input, 32));

procedure reverseBits(input: int) returns (result: int)
  requires 0 <= input && input <= 2147483646;
  requires input mod 2 == 0;
  ensures result == ReversedBitPrefix(input, 32);
{
  var n: int;
  var rev: int;
  var i: int;
  var bit: int;

  n := input;
  rev := 0;
  i := 0;
  assert ReverseBitState(input, i, n, rev);
  while (i < 32 && n > 0)
    invariant 0 <= i && i <= 32;
    invariant 0 <= n;
    invariant ReverseBitState(input, i, n, rev);
  {
    bit := n mod 2;
    rev := rev + bit * Pow2(31 - i);
    n := n div 2;
    i := i + 1;
  }
  result := rev;
}
