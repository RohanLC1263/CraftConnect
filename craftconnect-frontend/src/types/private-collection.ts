/**
 * Frontend types for The Private Collection
 */

export interface CatalogEntry {
    catalog_entry_id: string;
    mission_id?: string;
    title: string;
    image_url: string;
    cataloged_date: string;
    craft_identity?: string;
    state: 'CURATED_CATALOG' | 'sealed';
}

export interface PrivateCollectionProps {
    entries: CatalogEntry[];
    onEntryClick?: (entryId: string) => void;
    onCreateNew?: () => void;
    onDeleteEntry?: (entryId: string) => void;
    onDeleteAll?: () => void;
    className?: string;
}
