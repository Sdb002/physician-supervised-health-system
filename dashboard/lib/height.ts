/* Height as people in Bangladesh usually know it (feet and inches) and as
 * the patient record keeps it (centimetres). */

const CM_PER_INCH = 2.54;

/** 160 cm -> 5 ft 3 in, to the half inch. */
export function feetAndInches(cm: number): { feet: number; inches: number } {
  const total = Math.round((cm / CM_PER_INCH) * 2) / 2;
  const feet = Math.floor(total / 12);
  return { feet, inches: total - feet * 12 };
}

/** 5 ft 3 in -> 160 cm, to the millimetre. */
export function centimetres(feet: number, inches: number): number {
  return Math.round((feet * 12 + inches) * CM_PER_INCH * 10) / 10;
}
