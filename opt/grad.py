import numpy as np
import matplotlib.pyplot as plt
from scipy.special import lambertw


# ============================================================
# 1. Целевая функция и её градиент
# ============================================================
def f(v):
    x, y = v
    return x**2 + y**2 + np.exp(x + y)

def grad(v):
    x, y = v
    e = np.exp(x + y)
    return np.array([2*x + e, 2*y + e])


# ============================================================
# 2. Градиентный спуск с линейным поиском по Армихо
# ============================================================
def gradient_descent(f, grad, x0,
                     tol=1e-6, max_iter=100_000,
                     alpha0=1.0, c=1e-4, shrink=0.5):
    x  = np.asarray(x0, float).copy()
    fx = f(x)
    history = [x.copy()]
    k = 0
    for k in range(max_iter):
        g = grad(x)
        if np.linalg.norm(g) < tol:
            break
        alpha = alpha0
        while f(x - alpha * g) > fx - c * alpha * np.dot(g, g):
            alpha *= shrink
            if alpha < 1e-16:
                break
        x  = x - alpha * g
        fx = f(x)
        history.append(x.copy())
    return x, fx, k + 1, np.array(history)


# ============================================================
# 3. Запуск для tol=1e-5
# ============================================================
x0  = np.array([1.0, 0.0])
xs  = -0.5 * float(lambertw(1.0).real)
print(f"Аналитика: x* = {xs:.8f}, f* = {f(np.array([xs, xs])):.10f}\n")

tol = 1e-5
x_opt, f_opt, it, hist = gradient_descent(
    f, grad, x0, tol=tol,
    alpha0=1.0, c=1e-4, shrink=0.5)
print(f"=== tol = {tol:g} ===")
print(f"  x*      = ({x_opt[0]: .8f}, {x_opt[1]: .8f})")
print(f"  f(x*)   = {f_opt:.10f}")
print(f"  итераций= {it}")
print(f"  |∇f|    = {np.linalg.norm(grad(x_opt)):.3e}\n")


# ============================================================
# 4. Визуализация траектории
# ============================================================
fig, ax = plt.subplots(figsize=(9, 8))

xg = np.linspace(-3.0, 2.5, 600)
yg = np.linspace(-3.0, 2.0, 600)
X, Y = np.meshgrid(xg, yg)
Z = X**2 + Y**2 + np.exp(X + Y)

lv = np.linspace(Z.min() + 0.01, Z.max(), 50)
cs = ax.contour(X, Y, Z, levels=lv, cmap='coolwarm', linewidths=0.8)
ax.clabel(cs, inline=True, fontsize=6, fmt="%.1f")

# Траектория для tol=1e-5
ax.plot(hist[:, 0], hist[:, 1], 'o-', color='purple', lw=1.5, ms=4,
        label=f"tol={tol:g} ({it} итер.)")
ax.plot(x_opt[0], x_opt[1], '*', color='purple', ms=18, mec='k', mew=0.8)

# Вывод итогового значения функции на графике
ax.text(x_opt[0] + 0.15, x_opt[1] + 0.15, f'f(x*)={f_opt:.4f}',
        fontsize=9, color='purple', fontweight='bold',
        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8))

ax.plot(x0[0], x0[1], 'ks', ms=11, label='x₀ = (1, 0)')
ax.plot(xs, xs, 'p', color='gold', mec='k', ms=16,
        label=f'аналит. минимум ({xs:.4f}, {xs:.4f})')

ax.set_xlabel('x')
ax.set_ylabel('y')
ax.set_title(r'Градиентный спуск (Armijo): $f=x^2+y^2+e^{x+y}$')
ax.legend(loc='upper right', fontsize=9)
ax.set_aspect('equal')
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.show()
