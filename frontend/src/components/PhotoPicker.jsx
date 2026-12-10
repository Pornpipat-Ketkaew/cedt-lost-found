import { Camera, X } from 'lucide-react'
import { useEffect, useMemo } from 'react'

// A file input with a preview. Calls onChange(file) or onChange(null).
export default function PhotoPicker({ file, onChange, currentUrl, label = 'Add a photo' }) {
  // A temporary browser URL for the chosen file, so it can be shown before upload.
  const preview = useMemo(() => (file ? URL.createObjectURL(file) : null), [file])
  useEffect(() => () => preview && URL.revokeObjectURL(preview), [preview]) // free memory when the file changes

  const shown = preview || currentUrl
  return (
    <div className="photo-picker">
      {shown ? (
        <div className="photo-preview">
          <img src={shown} alt="Selected" />
          {file && (
            <button type="button" className="icon-btn photo-remove" onClick={() => onChange(null)} title="Remove photo">
              <X size={16} />
            </button>
          )}
        </div>
      ) : null}
      <label className="photo-drop">
        <Camera size={20} />
        <span>{shown ? 'Choose a different photo' : label}</span>
        <small>JPG, PNG or WEBP, up to 5 MB</small>
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp,image/gif"
          onChange={(event) => onChange(event.target.files[0] || null)}
        />
      </label>
    </div>
  )
}
