def fibonacci(n):
    if n <= 0:
        return 0
    elif n == 1:
        return 1
    else:
        a, b = 0, 1
        for _ in range(2, n + 1):
            a, b = b, a + b
        return b
    
output = 0
try:
    n = int(input())
    if 0 <= n <= 90:
        output = fibonacci(n)

except ValueError:
    pass

print(output)