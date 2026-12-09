#include <stdlib.h>

int factorial(int n)
{
    if (n <= 1) {
        return 1;
    }
    return n * factorial(n - 1);
}

int main(void)
{
    int *p = malloc(16);
    free(p);
    goto done;
done:
    return 0;
}
