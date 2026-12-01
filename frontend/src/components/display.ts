/** Remove the seed-only prefix for presentation; never change stored names. */
export function displayName(value: string): string {
    return value.replace(/^Demo\s*\|\s*/i, '').trim() || value;
}
