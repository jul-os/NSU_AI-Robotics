import numpy as np
import matplotlib.pyplot as plt
from scipy.special import lambertw


# --- Целевая функция и градиент (градиент — только для проверки) ---
def f(v):
    x, y = v
    return x**2 + y**2 + np.exp(x + y)

def grad(v):
    x, y = v
    e = np.exp(x + y)
    return np.array([2*x + e, 2*y + e])


def hooke_jeeves(f, x0, step0=0.5, rho=0.5, tol=1e-6, max_iter=10_000):
    x = np.asarray(x0, dtype=float).copy()
    n = x.size
    step = (np.full(n, float(step0)) if np.isscalar(step0)
            else np.asarray(step0, dtype=float).copy())
    fx = f(x)

    def explore(xb, fb):
        xc, fc = xb.copy(), fb
        for i in range(n):
            trial = xc.copy(); trial[i] += step[i]
            ft = f(trial)
            if ft < fc:
                xc, fc = trial, ft
                continue
            trial = xc.copy(); trial[i] -= step[i]
            ft = f(trial)
            if ft < fc:
                xc, fc = trial, ft
        return xc, fc

    history = [x.copy()]
    n_iter = 0
    while n_iter < max_iter:
        n_iter += 1
        x1, f1 = explore(x, fx)
        if f1 < fx:
            x_prev, f_prev = x, fx
            x_curr, f_curr = x1, f1
            while True:
                x_p = x_curr + (x_curr - x_prev)
                f_p = f(x_p)
                x_e, f_e = explore(x_p, f_p)
                if f_e < f_curr:
                    x_prev, f_prev = x_curr, f_curr
                    x_curr, f_curr = x_e, f_e
                else:
                    break
            x, fx = x_curr, f_curr
            history.append(x.copy())
        else:
            step *= rho
            if np.all(step < tol):
                break
    return x, fx, n_iter, np.array(history)


# --- Запуск для двух точностей ---
x0    = np.array([1.0, 1.0])
delta = np.array([1.0, 1.0])
tau   = 2.0
rho   = 1.0 / tau

results = {}
for tol in (1e-3, 1e-5):
    x_opt, f_opt, iters, hist = hooke_jeeves(f, x0, step0=delta, rho=rho,
                                             tol=tol, max_iter=100_000)
    results[tol] = dict(x=x_opt, fx=f_opt, it=iters, hist=hist)
    print(f"=== tol = {tol:g} ===")
    print(f"  x*     = ({x_opt[0]: .8f}, {x_opt[1]: .8f})")
    print(f"  f(x*)  = {f_opt:.10f}")
    print(f"  итераций (внешних): {iters},  точек в траектории: {len(hist)}")

# Аналитический минимум через W Ламберта
xs = -0.5 * float(lambertw(1.0).real)
print(f"Аналитика: x* = {xs:.8f}, f* = {f(np.array([xs, xs])):.10f}, "
      f"|∇f| = {np.linalg.norm(grad(np.array([xs, xs]))):.2e}")


# --- Визуализация ---
fig, ax = plt.subplots(figsize=(8, 7))

xg = np.linspace(-1.0, 1.3, 500)
yg = np.linspace(-0.9, 0.5, 500)
X, Y = np.meshgrid(xg, yg)
Z = X**2 + Y**2 + np.exp(X + Y)
lv = np.geomspace(Z.min() + 0.01, 15, 28)
cs = ax.contour(X, Y, Z, levels=lv, cmap='viridis', linewidths=0.9)
ax.clabel(cs, inline=True, fontsize=7, fmt="%.2f")

colors = {1e-3: 'tab:red', 1e-5: 'tab:blue'}
for tol, r in results.items():
    h = r['hist']
    ax.plot(h[:, 0], h[:, 1], 'o-', color=colors[tol], lw=1.3, ms=4,
            label=f"tol={tol:g} ({len(h)} точек)")
    ax.plot(r['x'][0], r['x'][1], '*', color=colors[tol], ms=16,
            mec='k', mew=0.8)

ax.plot(x0[0], x0[1], 'ks', ms=10, label='x₀ = (1, 0)')
ax.plot(xs, xs, 'p', color='gold', mec='k', ms=16,
        label=f'аналит. минимум ({xs:.3f}, {xs:.3f})')

ax.set_xlabel('x'); ax.set_ylabel('y')
ax.set_title(r'Хук-Дживс: $f(x,y)=x^2+y^2+e^{x+y}$, $\Delta=(1,1)$, $\tau=2$')
ax.legend(loc='upper right', fontsize=9)
ax.set_aspect('equal'); ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.show()