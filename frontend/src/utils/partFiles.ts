/** Fichiers de pièce acceptés à l'import (extensions en minuscules, avec le point). */
export const PART_EXTENSIONS = ['.svg', '.dxf'] as const;

/** Valeur de l'attribut `accept` des sélecteurs de fichier de pièce. */
export const PART_ACCEPT = PART_EXTENSIONS.join(',');

/** Longueur maximale d'un nom de fichier de pièce, en caractères Unicode (comme le serveur). */
export const MAX_FILE_NAME_CHARS = 255;

/** Vrai si le nom de fichier dépasse `MAX_FILE_NAME_CHARS` caractères Unicode. */
export function isFileNameTooLong(fileName: string): boolean {
  return [...fileName].length > MAX_FILE_NAME_CHARS;
}

/** Vrai si le nom de fichier porte une extension de pièce acceptée, sans tenir compte de la casse. */
export function isPartFile(fileName: string): boolean {
  const lower = fileName.toLowerCase();
  return PART_EXTENSIONS.some((extension) => lower.endsWith(extension));
}

/**
 * Extension d'un nom de fichier en minuscules, point compris, comme `os.path.splitext` :
 * `""` sans point, et les points du début du nom ne comptent pas.
 */
export function fileExtension(fileName: string): string {
  const base = fileName.slice(Math.max(fileName.lastIndexOf('/'), fileName.lastIndexOf('\\')) + 1);
  const leadingDots = base.length - base.replace(/^\.+/, '').length;
  const dot = base.lastIndexOf('.');
  return dot > leadingDots ? base.slice(dot).toLowerCase() : '';
}
