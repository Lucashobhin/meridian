import type { Task } from '../types';
import type { Context, ActionSpec } from '../ui';

function fileContent(file: File): Promise<string> {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result).split(',')[1]);
        reader.onerror = () => reject(new Error('Could not read the selected file.'));
        reader.readAsDataURL(file);
    });
}

export function evidenceUpload(ctx: Context, task: Task): ActionSpec {
    return {
        title: 'Submit evidence',
        description: `${task.title} — PDF, PNG, JPEG or TXT, up to 2 MiB.`,
        submit: 'Upload document',
        content: (
            <label className="field">
                <span>Supporting document</span>
                <input name="file" type="file" accept="application/pdf,image/png,image/jpeg,text/plain,.txt,.pdf,.png,.jpg,.jpeg" required />
            </label>
        ),
        run: async form => {
            const file = form.get('file');
            if (!(file instanceof File) || file.size < 1 || file.size > 2097152) {
                throw new Error('Choose a nonempty file no larger than 2 MiB.');
            }
            const fallback: Record<string, string> = { txt: 'text/plain', pdf: 'application/pdf', png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg' };
            const mime = file.type || fallback[file.name.split('.').pop()?.toLowerCase() || ''];
            if (!['application/pdf', 'image/png', 'image/jpeg', 'text/plain'].includes(mime)) {
                throw new Error('Unsupported file type.');
            }
            await ctx.api.write(`/compliance/tasks/${task.id}/evidence`, {
                original_filename: file.name,
                content_type: mime,
                content_base64: await fileContent(file),
            });
        },
        success: 'Evidence submitted for review.',
    };
}
