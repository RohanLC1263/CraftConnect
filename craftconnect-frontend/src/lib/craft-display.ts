export function formatCraftClassName(value: string | null | undefined): string {
    if (!value) return ""

    const withoutPrefix = value.split('.').pop() || value
    return withoutPrefix.replace(/_/g, ' ').trim()
}

export function formatCraftClassNameLower(value: string | null | undefined): string {
    return formatCraftClassName(value).toLowerCase()
}
