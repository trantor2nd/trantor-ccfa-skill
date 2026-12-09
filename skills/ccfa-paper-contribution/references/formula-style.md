# 公式与段落

仅在用户要求贡献包含公式时使用。公式引导句末使用冒号，是普通正文不使用冒号的明确例外。

| 公式结尾 | LaTeX 源码规则 |
| --- | --- |
| 逗号 | 在 `\end{equation}` 后下一行直接写续文，中间不空行，首字母小写 |
| 句号 | 在 `\end{equation}` 后空一行，再写新段落，首字母大写 |

不换行指不以空行另起段落，不要求公式与续文处于同一视觉行。

逗号结尾的示例为

```latex
The state update is defined as:
\begin{equation}
h_{t+1} = f(h_t, x_t),
\end{equation}
where $h_t$ denotes the state at step $t$.
```

句号结尾的示例为

```latex
The state update is defined as:
\begin{equation}
h_{t+1} = f(h_t, x_t).
\end{equation}

The updated state conditions the next action.
```

不插入额外的 `\\` 代替源码空行。独立公式由 LaTeX 正常排版，用户明确要求公式时允许贡献围绕独立公式排版。
