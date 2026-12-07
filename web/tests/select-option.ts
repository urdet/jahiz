import type {Locator} from '@playwright/test';

// Exercise the accessible control while resolving version IDs to their displayed labels.
export async function selectValue(field: Locator, value: string) {
  if (await field.evaluate(element => element.tagName === 'SELECT')) {
    await field.selectOption(value);
    return;
  }
  const wrapper = field.locator('..');
  const label = await wrapper.locator('select').evaluate((element, target) =>
    [...(element as HTMLSelectElement).options].find(option => option.value === target)?.text, value);
  if (!label) throw new Error('Missing selection ' + value);
  await field.fill(label);
  await wrapper.getByRole('option', {name: label, exact: true}).click();
}
