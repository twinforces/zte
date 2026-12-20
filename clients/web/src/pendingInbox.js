export function seatAlreadySigned(proposal, actor) {
  return (proposal?.signed_seat_ids || []).includes(actor);
}
