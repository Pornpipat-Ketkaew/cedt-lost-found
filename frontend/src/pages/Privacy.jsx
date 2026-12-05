import { ShieldCheck } from 'lucide-react'

// A plain-language privacy notice (PDPA). Edit the contact line before launch.
export default function Privacy() {
  return (
    <article className="narrow prose">
      <h1><ShieldCheck size={28} /> Privacy notice</h1>
      <p className="muted">CEDT Lost &amp; Found is a student project to help people at CEDT, Chulalongkorn University, get lost items back.</p>

      <h2>What we collect</h2>
      <ul>
        <li><strong>Your account:</strong> name, university email, and optionally your student ID and Discord name.</li>
        <li><strong>What you post:</strong> item descriptions, places, photos, and messages you send with a claim.</li>
        <li>Your password is never stored. We keep only a scrambled version (a bcrypt hash).</li>
      </ul>

      <h2>Why</h2>
      <p>Only to return lost items: to show posts, and to let the finder and the owner contact each other.</p>

      <h2>Who can see it</h2>
      <ul>
        <li><strong>Everyone:</strong> posts, their photos, and the poster's name.</li>
        <li><strong>Only the poster:</strong> the secret detail of a found item, and the claims sent to them, including the claimer's email and Discord.</li>
        <li><strong>Only after a claim is approved:</strong> the poster's email and Discord, shown to the person whose claim was approved.</li>
        <li><strong>Staff (TAs and office staff)</strong> can see claims so they can help, and can remove posts.</li>
      </ul>
      <p>Photos are re-saved when uploaded, which removes hidden location data. We never sell or share your data with anyone else.</p>

      <h2>How long we keep it</h2>
      <p>Until you delete it. You can delete a post at any time, or delete your whole account from <strong>My items</strong>, which removes your posts, claims and photos.</p>

      <h2>Contact</h2>
      <p>Questions or requests: contact the CEDT Lost &amp; Found team through the CEDT office.</p>
    </article>
  )
}
