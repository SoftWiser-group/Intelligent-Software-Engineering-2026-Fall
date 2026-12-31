/* Check whether an integer is a decimal palindrome. */
int isPalindrome(int x) {
    if (x < 0)
        return 0;
    if (x != 0 && x % 10 == 0)
        return 0;
    int rev = 0;
    while (x > rev) {
        rev = 10 * rev + x % 10;
        x /= 10;
    }
    return x == rev || x == rev / 10;
}
