/* Check whether two strings are anagrams. */
int isAnagram(char *s, char *t) {
    int counts[26];
    for (int i = 0; i < 26; i++)
        counts[i] = 0;
    for (int i = 0; s[i] != 0; i++)
        counts[s[i] - 97]++;
    for (int i = 0; t[i] != 0; i++)
        counts[t[i] - 97]--;
    for (int i = 0; i < 26; i++)
        if (counts[i] != 0)
            return 0;
    return 1;
}
