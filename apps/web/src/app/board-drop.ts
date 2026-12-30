import type { PropertyValue } from "@trameo/workspace";

/**
 * People of a row once its card is dropped in the column of `person` on a board (#915). The
 * card shows in the column of the first person: only that one is replaced. The column of
 * the rows without anyone empties the value.
 */
export function peopleAfterDrop(
  value: PropertyValue | undefined,
  person: string,
): PropertyValue | undefined {
  if (!person) return undefined;
  const others = Array.isArray(value) ? (value as readonly string[]).slice(1) : [];
  return [person, ...others.filter((id) => id !== person)];
}
