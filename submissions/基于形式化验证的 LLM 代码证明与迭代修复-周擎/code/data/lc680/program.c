/* Check whether at most one deletion yields a palindrome. */
int validPalindrome(char *s) {
    int n = 0;
    while (s[n] != 0)
        n++;
    int l = 0, r = n - 1;
    while (l < r && s[l] == s[r]) {
        l++;
        r--;
    }
    if (l >= r)
        return 1;
    for (int choice = 0; choice <= 1; choice++) {
        int a = l + choice, b = r - 1 + choice;
        while (a < b && s[a] == s[b]) {
            a++;
            b--;
        }
        if (a >= b)
            return 1;
    }
    return 0;
}
