# 图的源文件

`*.mmd` 是 Mermaid 源文件，渲染结果在 `../img/diag_*.png`，配色和字体在 `_mermaid.json`。

改了源文件后重新渲染（需要 Node.js）：

```bash
npx -y @mermaid-js/mermaid-cli -i arch_layers.mmd -o ../img/diag_arch_layers.png -c _mermaid.json -b white -s 2
```

PyCharm、VS Code（装 Mermaid 插件）、Typora 也能直接预览 `.mmd` 内容。
