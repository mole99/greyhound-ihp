# Find first FF/D to constrain edge pin input with synchronizer without hold buffers
proc getFFCellfromQNet {qnet_name} {
    set qnet [get_nets -quiet $qnet_name]

    if {[llength $qnet] != 1} {
        foreach qn $qnet {
            puts "Q net: [get_name $qn]"
        }

        error "Multiple Q nets."
    }

    set qnet [lindex $qnet 0]
    set qpins [get_pins -of_objects $qnet]

    if {[llength $qpins] == 0} {
        error "No pins found on Q net: ${qnet_name}"
    }

    set ff_cell ""

    foreach qp $qpins {
        set cell [get_cells -of_objects $qp]

        if {[llength $cell] != 1} {
            continue
        }

        set c [lindex $cell 0]
        set pin_name [get_property $qp name]
        set ref_name [get_property $c ref_name]

        # Only Q pins can be the FF driver.
        if {$pin_name ne "Q"} {
            continue
        }

        if {$ref_name ne "sg13g2_dfrbpq_1"} {
            error "Q net is driven by non sg13g2_dfrbpq_1 cell."
        }

        set ff_cell $c
    }

    if {$ff_cell eq ""} {
        error "No FF for Q net found."
    }

    return $ff_cell
}

proc getCDCDPinFromQNet {port qnet_name} {
    puts "Find FF/D ${port} -> ${qnet_name}."

    set ff_cell [getFFCellfromQNet $qnet_name]
    if {[llength $ff_cell] == 0} {
        return {}
    }
    
    set ff_name [get_property $ff_cell name]
    set dpins [get_pins -of_objects $ff_cell -filter {name == D}]
    set dpin [lindex $dpins 0]
    set dnets [get_nets -of_objects $dpin]
    set dnet [lindex $dnets 0]
    set dnet_name [get_property $dnet full_name]
    puts "  CDC: ${port} -> ... -> ${dnet_name} -> ${ff_name}/D"

    return $dpin
}
