// Adds items to the end of the list, skipping any id already shown.
export function appendNew(list, items) {
  const shown = new Set(list.map((item) => item.id));
  return [...list, ...items.filter((item) => !shown.has(item.id))];
}
