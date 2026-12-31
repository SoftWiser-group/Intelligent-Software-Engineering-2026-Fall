// Verify the decimal digital root.

function DecimalDigitSum(n: int) returns (int);

axiom (forall n: int :: 0 <= n && n < 10 ==> DecimalDigitSum(n) == n);

axiom (forall n: int :: 10 <= n ==>
  DecimalDigitSum(n) == n mod 10 + DecimalDigitSum(n div 10));
function RepeatedDigitSum(n: int) returns (int);

axiom (forall n: int :: 0 <= n && n < 10 ==> RepeatedDigitSum(n) == n);

axiom (forall n: int :: 10 <= n ==>
  RepeatedDigitSum(n) == RepeatedDigitSum(DecimalDigitSum(n)));

axiom (forall n: int :: 0 < n ==>
  DecimalDigitSum(n) == n mod 10 + DecimalDigitSum(n div 10));

axiom (forall n: int :: 0 <= n ==> 0 <= DecimalDigitSum(n));

procedure addDigits(input: int) returns (result: int)
  requires 0 <= input && input <= 2147483647;
  ensures result == RepeatedDigitSum(input);
{
  var num: int;
  var sum: int;
  var before: int;

  num := input;
  while (num >= 10)
    invariant 0 <= num;
    invariant RepeatedDigitSum(num) == RepeatedDigitSum(input);
  {
    before := num;
    sum := 0;
    while (num > 0)
      invariant 0 <= num && num <= before;
      invariant sum >= 0;
      invariant sum + DecimalDigitSum(num) == DecimalDigitSum(before);
    {
      sum := sum + num mod 10;
      num := num div 10;
    }
    assert sum == DecimalDigitSum(before);
    num := sum;
  }
  result := num;
}
