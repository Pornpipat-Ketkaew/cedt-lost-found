import { Backpack, CircleHelp, IdCard, KeyRound, Milk, PencilLine, Shirt, Smartphone, Wallet } from 'lucide-react'

// Must match "Category" in backend/schemas.py
export const CATEGORIES = [
  { value: 'electronics', label: 'Electronics', icon: Smartphone },
  { value: 'wallet', label: 'Wallet', icon: Wallet },
  { value: 'id-card', label: 'ID card', icon: IdCard },
  { value: 'keys', label: 'Keys', icon: KeyRound },
  { value: 'bag', label: 'Bag', icon: Backpack },
  { value: 'bottle', label: 'Bottle', icon: Milk },
  { value: 'clothing', label: 'Clothing', icon: Shirt },
  { value: 'stationery', label: 'Stationery', icon: PencilLine },
  { value: 'other', label: 'Other', icon: CircleHelp },
]

export const categoryOf = (value) => CATEGORIES.find((c) => c.value === value) || CATEGORIES.at(-1)
