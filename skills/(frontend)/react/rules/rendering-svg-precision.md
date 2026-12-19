# rendering-svg-precision

**Impact: LOW | file size**

## Reduce SVG Coordinate Precision

```xml
<!-- ❌ Unnecessary precision -->
<path d="M123.456789,78.901234 L90.123456,56.789012" />

<!-- ✅ Rounded — smaller file, visually identical -->
<path d="M123.5,78.9 L90.1,56.8" />
```
