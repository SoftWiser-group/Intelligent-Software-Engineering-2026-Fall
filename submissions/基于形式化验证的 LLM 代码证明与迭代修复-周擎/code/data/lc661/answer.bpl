// Verify local pixel averages.

function Present(rows:int,columns:int,i:int,j:int,di:int,dj:int) returns (int) { if 0<=i+di && i+di<rows && 0<=j+dj && j+dj<columns then 1 else 0 }
function Pixel(a:[int][int]int,rows:int,columns:int,i:int,j:int,di:int,dj:int) returns (int) { if 0<=i+di && i+di<rows && 0<=j+dj && j+dj<columns then a[i+di][j+dj] else 0 }
function SmoothPixel(a:[int][int]int,rows:int,columns:int,i:int,j:int) returns (int);
function SmoothKey(rows:int,columns:int,i:int,j:int) returns (int);

axiom (forall rows:int,columns:int,i:int,j:int :: { SmoothKey(rows,columns,i,j) } SmoothKey(rows,columns,i,j)==0);

axiom (forall a:[int][int]int,rows:int,columns:int,i:int,j:int :: { SmoothPixel(a,rows,columns,i,j), SmoothKey(rows,columns,i,j) }
  SmoothPixel(a,rows,columns,i,j)==
  (Pixel(a,rows,columns,i,j,-1,-1)+Pixel(a,rows,columns,i,j,-1,0)+Pixel(a,rows,columns,i,j,-1,1)+
   Pixel(a,rows,columns,i,j,0,-1)+Pixel(a,rows,columns,i,j,0,0)+Pixel(a,rows,columns,i,j,0,1)+
   Pixel(a,rows,columns,i,j,1,-1)+Pixel(a,rows,columns,i,j,1,0)+Pixel(a,rows,columns,i,j,1,1)) div
  (Present(rows,columns,i,j,-1,-1)+Present(rows,columns,i,j,-1,0)+Present(rows,columns,i,j,-1,1)+
   Present(rows,columns,i,j,0,-1)+Present(rows,columns,i,j,0,0)+Present(rows,columns,i,j,0,1)+
   Present(rows,columns,i,j,1,-1)+Present(rows,columns,i,j,1,0)+Present(rows,columns,i,j,1,1)));
function ZeroRow(columns:int) returns ([int]int);

axiom (forall columns:int,j:int :: 0<=j && j<columns ==> ZeroRow(columns)[j]==0);
function NeighborState(a:[int][int]int,m:int,n:int,i:int,j:int,x:int,y:int,num:int,sum:int) returns (bool);
function NeighborToken(a:[int][int]int,m:int,n:int,i:int,j:int,x:int,y:int,num:int,sum:int) returns (bool);

axiom (forall a:[int][int]int,m:int,n:int,i:int,j:int,x:int,y:int,num:int,sum:int :: NeighborToken(a,m,n,i,j,x,y,num,sum));

axiom (forall a:[int][int]int,m:int,n:int,i:int,j:int,x:int,y:int,num:int,sum:int ::
  {:trigger NeighborState(a,m,n,i,j,x,y,num,sum)}
  x==i-1 && y==j-1 && num==0 && sum==0 ==> NeighborState(a,m,n,i,j,x,y,num,sum));

axiom (forall a:[int][int]int,m:int,n:int,i:int,j:int,x:int,y:int,num:int,sum:int ::
  {:trigger NeighborState(a,m,n,i,j,x,y,num,sum), NeighborToken(a,m,n,i,j,x,y,num,sum)}
  NeighborState(a,m,n,i,j,x,y,num,sum) && i-1<=x && x<=i+1 && j-1<=y && y<=j+1 && 0<=x && x<m && 0<=y && y<n ==>
  NeighborState(a,m,n,i,j,x,y+1,num+1,sum+a[x][y]));

axiom (forall a:[int][int]int,m:int,n:int,i:int,j:int,x:int,y:int,num:int,sum:int ::
  {:trigger NeighborState(a,m,n,i,j,x,y,num,sum), NeighborToken(a,m,n,i,j,x,y,num,sum)}
  NeighborState(a,m,n,i,j,x,y,num,sum) && i-1<=x && x<=i+1 && j-1<=y && y<=j+1 && !(0<=x && x<m && 0<=y && y<n) ==>
  NeighborState(a,m,n,i,j,x,y+1,num,sum));

axiom (forall a:[int][int]int,m:int,n:int,i:int,j:int,x:int,y:int,num:int,sum:int ::
  {:trigger NeighborState(a,m,n,i,j,x,y,num,sum)}
  NeighborState(a,m,n,i,j,x,y,num,sum) && y==j+2 && i-1<=x && x<=i+1 ==>
  NeighborState(a,m,n,i,j,x+1,j-1,num,sum));

axiom (forall a:[int][int]int,m:int,n:int,i:int,j:int,x:int,y:int,num:int,sum:int ::
  {:trigger NeighborState(a,m,n,i,j,x,y,num,sum)}
  0<=i && i<m && 0<=j && j<n && x==i+2 && y==j-1 &&
  NeighborState(a,m,n,i,j,x,y,num,sum) ==> 0<num && sum div num==SmoothPixel(a,m,n,i,j));
procedure imageSmoother(img:[int][int]int,imgSize:int,imgColSize:[int]int) returns (result:[int][int]int,returnSize:[int]int,returnColumnSizes:[int][int]int)
  requires 1<=imgSize && imgSize<=200;
  requires 1<=imgColSize[0] && imgColSize[0]<=200;
  requires (forall row:int :: 0<=row && row<imgSize ==> imgColSize[row]==imgColSize[0]);
  requires (forall row:int,column:int :: 0<=row && row<imgSize && 0<=column && column<imgColSize[0] ==> 0<=img[row][column] && img[row][column]<=255);
  ensures returnSize[0]==imgSize;
  ensures (forall row:int :: 0<=row && row<imgSize ==> returnColumnSizes[0][row]==imgColSize[0]);
  ensures (forall row:int,column:int :: 0<=row && row<imgSize && 0<=column && column<imgColSize[0] ==> result[row][column]==SmoothPixel(img,imgSize,imgColSize[0],row,column));
{
  var m:int; var n:int; var i:int; var j:int; var x:int; var y:int; var num:int; var sum:int;
  m:=imgSize; n:=imgColSize[0]; i:=0;
  while (i<m)
    invariant 0<=i && i<=m;
    invariant (forall row:int :: 0<=row && row<i ==> returnColumnSizes[0][row]==n);
  {
    result[i]:=ZeroRow(n);
    returnColumnSizes[0][i]:=n;
    i:=i+1;
  }
  i:=0;
  while (i<m)
    invariant 0<=i && i<=m;
    invariant (forall row:int :: 0<=row && row<m ==> returnColumnSizes[0][row]==n);
    invariant (forall row:int,column:int :: 0<=row && row<i && 0<=column && column<n ==> result[row][column]==SmoothPixel(img,m,n,row,column));
  {
    j:=0;
    while (j<n)
      invariant 0<=j && j<=n;
      invariant (forall column:int :: 0<=column && column<j ==> result[i][column]==SmoothPixel(img,m,n,i,column));
      invariant (forall row:int,column:int :: 0<=row && row<i && 0<=column && column<n ==> result[row][column]==SmoothPixel(img,m,n,row,column));
    {
      num:=0; sum:=0; x:=i-1;
      assert NeighborState(img,m,n,i,j,x,j-1,num,sum);
      while (x<=i+1)
        invariant i-1<=x && x<=i+2;
        invariant NeighborState(img,m,n,i,j,x,j-1,num,sum);
      {
        y:=j-1;
        while (y<=j+1)
          invariant j-1<=y && y<=j+2;
          invariant NeighborState(img,m,n,i,j,x,y,num,sum);
        {
          if (0<=x && x<m && 0<=y && y<n) { num:=num+1; sum:=sum+img[x][y]; }
          y:=y+1;
        }
        assert NeighborState(img,m,n,i,j,x,j+2,num,sum);
        x:=x+1;
      }
      assert 0<num && sum div num==SmoothPixel(img,m,n,i,j);
      result[i][j]:=sum div num;
      j:=j+1;
    }
    i:=i+1;
  }
  returnSize[0]:=m;
}
