/* Count eligible attendance records. */
int checkRecord(int n) {
    int modulus = 1000000007;
    int p = 1, l = 0, ll = 0, a = 0, al = 0, all = 0;
    for (int i = 0; i < n; i++) {
        int noAbsence = ((p + l) % modulus + ll) % modulus;
        int oneAbsence = ((a + al) % modulus + all) % modulus;
        ll = l;
        l = p;
        p = noAbsence;
        all = al;
        al = a;
        a = (oneAbsence + noAbsence) % modulus;
    }
    int first = ((p + l) % modulus + ll) % modulus;
    int second = ((a + al) % modulus + all) % modulus;
    return (first + second) % modulus;
}
