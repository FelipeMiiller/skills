# Human-First Identifiers (Zero-UUID UI Pattern)

> **Rule:** Internal database identifiers (UUIDs, auto-increment IDs, composite keys) must never be displayed to or requested from end users as raw input. Always provide human-searchable selectors (Combobox, Autocomplete) resolved by **Name**, **Code/SKU**, **Email**, or **Document/Reference Number**.

---

## 1. Anti-Pattern vs. Human-First Pattern

```tsx
// ❌ ANTI-PATTERN: Exposing internal IDs
<Label>Resource ID (UUID) *</Label>
<Input placeholder="0192e2b3-57a1-7d12-8874-a02b1c3d4e51" />
```

Why this fails:
- End users do not know internal UUIDs and cannot type or verify them.
- Forces users to inspect URLs, exports, or other screens to copy-paste IDs.

**Solution:** Keep the UUID/ID strictly in form or component state (`form.setValue("resourceId", item.id)`), while the UI searches and displays human attributes (`name`, `code`, `email`, `reference`).

---

## 2. Canonical Searchable Combobox Pattern

```tsx
import { useState } from "react";
import { Check, ChevronsUpDown } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from "@/components/ui/command";

export interface SelectableEntity {
  id: string;        // Internal ID (kept hidden)
  label: string;     // Primary human-readable name
  code?: string;     // Secondary identifier (SKU, handle, code)
  meta?: string;     // Optional context (email, category, status)
}

interface EntitySelectorProps {
  items: SelectableEntity[];
  value: string;
  onSelect: (id: string) => void;
  placeholder?: string;
  searchPlaceholder?: string;
  emptyMessage?: string;
  disabled?: boolean;
}

export function EntitySelector({
  items,
  value,
  onSelect,
  placeholder = "Select an item...",
  searchPlaceholder = "Search by name or code...",
  emptyMessage = "No matching results found.",
  disabled,
}: EntitySelectorProps) {
  const [open, setOpen] = useState(false);
  const selected = items.find((item) => item.id === value);

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          variant="outline"
          role="combobox"
          aria-expanded={open}
          disabled={disabled}
          className="w-full justify-between font-normal text-left"
        >
          {selected ? (
            <div className="flex items-center gap-2 truncate">
              <span className="font-medium text-foreground">{selected.label}</span>
              {selected.code && (
                <span className="text-xs text-muted-foreground font-mono">
                  {selected.code}
                </span>
              )}
            </div>
          ) : (
            <span className="text-muted-foreground">{placeholder}</span>
          )}
          <ChevronsUpDown className="ml-2 h-4 w-4 shrink-0 opacity-50" />
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-[380px] p-0" align="start">
        <Command>
          <CommandInput placeholder={searchPlaceholder} />
          <CommandList>
            <CommandEmpty>{emptyMessage}</CommandEmpty>
            <CommandGroup>
              {items.map((item) => (
                <CommandItem
                  key={item.id}
                  value={`${item.label} ${item.code ?? ""} ${item.meta ?? ""}`}
                  onSelect={() => {
                    onSelect(item.id);
                    setOpen(false);
                  }}
                  className="flex items-center justify-between py-2 cursor-pointer"
                >
                  <div className="flex flex-col">
                    <span className="font-medium">{item.label}</span>
                    {(item.code || item.meta) && (
                      <span className="text-xs text-muted-foreground">
                        {[item.code, item.meta].filter(Boolean).join(" • ")}
                      </span>
                    )}
                  </div>
                  <Check
                    className={cn(
                      "h-4 w-4 shrink-0",
                      value === item.id ? "opacity-100" : "opacity-0"
                    )}
                  />
                </CommandItem>
              ))}
            </CommandGroup>
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );
}
```

## 3. Tables & Audit Contexts

- **Standard views**: Always display the resolved human name/reference instead of foreign-key UUIDs.
- **Technical/Audit views**: If an internal ID is genuinely needed for support or debugging, show a short truncated badge with a copy button (e.g., `#a02b1c3d` with `aria-label="Copy reference ID"`), never as the primary column.
