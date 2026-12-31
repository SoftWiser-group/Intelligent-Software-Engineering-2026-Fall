/* Check attendance award eligibility. */
int checkRecord(char *s) {
    int absent = 0, late = 0;
    for (int i = 0; s[i] != 0; i++) {
        if (s[i] == 65)
            absent++;
        if (s[i] == 76)
            late++;
        else
            late = 0;
        if (absent >= 2 || late >= 3)
            return 0;
    }
    return 1;
}
