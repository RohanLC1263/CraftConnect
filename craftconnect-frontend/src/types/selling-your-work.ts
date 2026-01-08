/**
 * Frontend types for 'Selling Your Work' educational layer
 */

import type { CatalogEntry } from './private-collection';

export interface EducationalModuleProps {
    id: string;
    title: string;
    description: string;
    className?: string;
}

export interface SellingYourWorkProps {
    catalogEntries: CatalogEntry[]; // For Section 2 examples
    className?: string;
}

export interface ModuleSection {
    title: string;
    content: string[]; // Array of paragraphs
    keyPoint?: string; // Optional emphasized takeaway
}
