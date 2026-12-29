"""Subnet Trainer: new subnetting questions every time."""
import ipaddress
import random

import streamlit as st

from modules import ui
from modules.games import leave_button, show_result

TITLE = "Subnet Trainer"
NEEDED = 7
STEPS = [("Easy", 4), ("Medium", 3), ("Hard", 3)]


def network(prefix):
    """A random address inside a random private network of this size."""
    first = random.choice([f"10.{random.randint(0, 255)}", f"172.{random.randint(16, 31)}", "192.168"])
    start = int(ipaddress.ip_address(first + ".0.0"))
    address = ipaddress.ip_address(start + random.randint(1, 65534))
    return address, ipaddress.ip_network(f"{address}/{prefix}", strict=False)


def explain(net):
    """Shows the block size method."""
    prefix = net.prefixlen
    place = (prefix - 1) // 8  # which of the four numbers changes
    block = 2 ** (8 * (place + 1) - prefix)
    name = ["first", "second", "third", "fourth"][place]
    return (f"/{prefix} is {net.netmask}. The {name} number goes up in steps of {block}. "
            f"This network is {net.network_address}, the next one starts after {net.broadcast_address}.")


def make(level, kind):
    prefix = {"Easy": random.randint(24, 28), "Medium": random.randint(25, 30), "Hard": random.randint(17, 23)}[level]
    address, net = network(prefix)
    while address in (net.network_address, net.broadcast_address):  # a real PC can't have these
        address, net = network(prefix)
    hosts = net.num_addresses - 2
    if kind == "mask":
        return f"What is the subnet mask for **/{prefix}**?", str(net.netmask), f"/{prefix} means {prefix} ones, then zeros. That is {net.netmask}."
    if kind == "hosts":
        return (f"How many **usable host addresses** does a **/{prefix}** network have?", str(hosts),
                f"32 − {prefix} = {32 - prefix} host bits. 2 to the power {32 - prefix} is {hosts + 2}. Take away 2, for the network and broadcast addresses: {hosts}.")
    if kind == "fit":
        need = random.randint(hosts // 2 + 1, hosts)
        return (f"Which **prefix** gives the smallest network for **{need} computers**? Write it like /24.", f"/{prefix}",
                f"/{prefix} has {hosts} usable addresses. /{prefix + 1} has only {max(hosts // 2 - 1, 0)}, which is not enough.")
    if kind == "network":
        return f"A PC has the address **{address}/{prefix}**. What is its **network address**?", str(net.network_address), explain(net)
    if kind == "broadcast":
        return f"A PC has the address **{address}/{prefix}**. What is the **broadcast address** of its network?", str(net.broadcast_address), explain(net)
    return (f"What is the **last usable address** in the network of **{address}/{prefix}**?", str(net.broadcast_address - 1),
            explain(net) + f" The last usable address is one before the broadcast address: {net.broadcast_address - 1}.")


def start(g):
    kinds = {"Easy": ["mask", "hosts", "fit", "network"], "Medium": ["network", "broadcast", "last"], "Hard": ["network", "broadcast", "last"]}
    g["items"] = []
    for level, count in STEPS:
        for kind in random.sample(kinds[level], count):
            g["items"].append((level, *make(level, kind)))
    g.update(number=0, score=0, given=None, seed=random.random())


def same(given, answer):
    clean = "".join(given.split()).replace(",", "")
    return clean == answer or (answer.startswith("/") and clean == answer[1:])


def play(g, _):
    if "items" not in g:
        start(g)
    total = len(g["items"])
    if g["number"] >= total:
        show_result(g, TITLE, g["score"], total, g["score"] >= NEEDED)
        return
    level, question, answer, why = g["items"][g["number"]]
    key = f"subnet-{g['seed']}-{g['number']}"
    st.markdown(f"**Question {g['number'] + 1} of {total}** · {g['score']} right")
    with st.container(key="card-question", border=True):
        ui.html(f'<span class="dd-badge" style="background:{ui.LEVEL_COLOUR[level]}">{level}</span>')
        st.markdown(f"#### {question}")
        if g["given"] is None:
            with st.form(key, border=False):
                given = st.text_input("Your answer", autocomplete="off")
                if st.form_submit_button("Check answer", type="primary"):
                    if given.strip():
                        g["given"] = given
                        g["score"] += same(given, answer)
                        st.rerun()
                    st.warning("Type an answer first.")
        else:
            if same(g["given"], answer):
                ui.note(why, ui.TEAL, "Correct!")
            else:
                ui.note(why, ui.CORAL, f"Not this time. The answer is {answer}")
                st.write(f"You wrote: {g['given']}")
            if st.button("See my score" if g["number"] + 1 == total else "Next question", key=f"{key}-next", type="primary"):
                g.update(number=g["number"] + 1, given=None)
                st.rerun()
    leave_button()
