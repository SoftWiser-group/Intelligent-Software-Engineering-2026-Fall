// Verify the nth Fibonacci number.

function Fibonacci(k: int) returns (int);

axiom Fibonacci(0) == 0;

axiom Fibonacci(1) == 1;

axiom (forall k: int :: 2 <= k ==> Fibonacci(k) == Fibonacci(k - 1) + Fibonacci(k - 2));

procedure fib(in_n: int) returns (result: int)
  requires 0 <= in_n && in_n <= 30;
  ensures result == Fibonacci(in_n);
{
  var p: int;
  var q: int;
  var r: int;
  var i: int;
  if (in_n < 2) {
    result := in_n;
    return;
  }
  p := 0;
  q := 0;
  r := 1;
  i := 2;
  while (i <= in_n)
    invariant 2 <= i && i <= in_n + 1;
    invariant q == Fibonacci(i - 2);
    invariant r == Fibonacci(i - 1);
  {
    p := q;
    q := r;
    r := p + q;
    i := i + 1;
  }
  result := r;
}
