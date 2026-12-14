// Red error box shown under a form when the backend says something went wrong.
import Icon from "./Icon.jsx";

export default function FormError({ message }) {
  if (!message) return null;
  return (
    <div className="alert alert-error" role="alert">
      <Icon name="alert" size={18} />
      <span>{message}</span>
    </div>
  );
}
