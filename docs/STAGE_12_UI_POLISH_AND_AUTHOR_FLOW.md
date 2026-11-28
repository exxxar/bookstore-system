# Stage 12 — UI polish and author workflow

## Changes
- Added consistent focus, hover and control styles for inputs, selects, textareas and buttons in storefront and admin.
- Added an explicit “Сохранить черновик” action in every wizard step. Draft stays local and is not submitted; the wizard step is restored on reopen.
- Exposed saved draft from the account sidebar and overview with a Continue action.
- After successful custom-book submission, show a confirmation modal with choices: create another book, go to the account to continue with the submitted project, or remain in the wizard.
- Moved the admin AI chapter editor into a large separate modal-window overlay with its own header and close control.

## Files
- `web/src/views/CustomBookView.vue`
- `web/src/views/AccountView.vue`
- `web/src/styles/main.css`
- `admin/src/App.vue`
- `admin/src/style.css`

## Notes
Drafts are currently stored in local browser storage and are not synchronized between devices or accounts.
