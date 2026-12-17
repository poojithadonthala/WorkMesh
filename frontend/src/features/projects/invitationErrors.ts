import { ApiRequestError } from "../../api/client";

export function invitationErrorMessage(err: unknown): string {
  if (err instanceof ApiRequestError) {
    if (err.status === 404) return err.message || "Invitation code was not found. Check the code and try again.";
    if (err.status === 409) return err.message || "This request conflicts with current project membership state.";
    if (err.status === 400) return err.fieldErrors[0]?.message || err.message;
    return err.message;
  }
  return "Something went wrong. Please try again.";
}
